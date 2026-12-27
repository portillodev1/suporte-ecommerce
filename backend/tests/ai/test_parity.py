"""O fake e o ChatOllama real, com transporte simulado, dão a mesma sequência."""

import json
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import httpx
import ollama
import pytest
from langchain_core.language_models import BaseChatModel

from support_api.ai.providers import Providers, create_providers
from tests.conftest import make_settings
from tests.fakes import ChatScript, FakeChatModel

QUESTION = [("system", "Regras"), ("user", "Pergunta")]


def line(text: str = "", **fields: Any) -> bytes:
    message = {"role": "assistant", "content": text}
    part = {"model": "gemma4:12b", "message": message, "done": False, **fields}
    return json.dumps(part).encode() + b"\n"


class LineStream(httpx.AsyncByteStream):
    def __init__(self, lines: tuple[bytes, ...]) -> None:
        self.lines = lines

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for item in self.lines:
            yield item


class SimulatedOllama:
    """Transporte que responde com um corpo fixo ou lança uma exceção, e guarda o que recebeu."""

    def __init__(
        self,
        *lines: bytes,
        status: int = 200,
        error: Exception | None = None,
    ) -> None:
        self.lines, self.status, self.error = lines, status, error
        self.sent: list[dict[str, Any]] = []
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if self.error:
            raise self.error
        self.requests.append(request)
        self.sent.append(json.loads(request.content or b"{}"))
        return httpx.Response(self.status, stream=LineStream(self.lines))

    def providers(self) -> Providers:
        return create_providers(make_settings(), httpx.MockTransport(self))


@dataclass
class Scenario:
    real: SimulatedOllama
    fake: ChatScript
    expected: list[object]


def chunk(text: str, done: bool | None = None, reason: str | None = None) -> tuple[object, ...]:
    return ("chunk", text, done, reason)


# O LangChain acrescenta este pedaço mesmo quando o stream foi cortado: não prova o fim.
LAST = chunk("")
DONE = line(done=True, done_reason="stop")
MISSING = '{"error":"model not found"}'

SCENARIOS = {
    "normal": Scenario(
        SimulatedOllama(line("Olá"), line(" mundo"), DONE),
        ChatScript(("Olá", " mundo")),
        [chunk("Olá"), chunk(" mundo"), chunk("", True, "stop"), LAST],
    ),
    "output_limit": Scenario(
        SimulatedOllama(line("Olá"), line(done=True, done_reason="length")),
        ChatScript(("Olá",), done_reason="length"),
        [chunk("Olá"), chunk("", True, "length"), LAST],
    ),
    "error_in_the_middle": Scenario(
        SimulatedOllama(line("Olá"), b'{"error":"boom"}\n'),
        ChatScript(("Olá",), error=ollama.ResponseError("boom"), error_after=1),
        [chunk("Olá"), (ollama.ResponseError, -1)],
    ),
    "end_without_done": Scenario(
        SimulatedOllama(line("Olá")),
        ChatScript(("Olá",), done=False),
        [chunk("Olá"), LAST],
    ),
    "ollama_down": Scenario(
        SimulatedOllama(error=httpx.ConnectError("refused")),
        ChatScript(error=httpx.ConnectError("refused")),
        [(httpx.ConnectError, None)],
    ),
    "model_missing": Scenario(
        SimulatedOllama(MISSING.encode(), status=404),
        ChatScript(error=ollama.ResponseError(MISSING, 404)),
        [(ollama.ResponseError, 404)],
    ),
}


async def stream_events(model: BaseChatModel) -> list[object]:
    events: list[object] = []
    try:
        async for item in model.astream(QUESTION):
            metadata = item.response_metadata
            events.append(chunk(item.text, metadata.get("done"), metadata.get("done_reason")))
    except Exception as error:
        events.append((type(error), getattr(error, "status_code", None)))
    return events


async def invoke_result(model: BaseChatModel) -> object:
    try:
        message = await model.ainvoke(QUESTION)
    except Exception as error:
        return type(error), getattr(error, "status_code", None)
    metadata = message.response_metadata
    return message.text, metadata.get("done"), metadata.get("done_reason")


@pytest.mark.parametrize("name", SCENARIOS)
async def test_stream_parity(name: str) -> None:
    scenario = SCENARIOS[name]

    assert await stream_events(scenario.real.providers().chat_model) == scenario.expected
    assert await stream_events(FakeChatModel(scenario.fake)) == scenario.expected


@pytest.mark.parametrize("name", SCENARIOS)
async def test_invoke_parity(name: str) -> None:
    scenario = SCENARIOS[name]

    real = await invoke_result(scenario.real.providers().rewrite_model)

    assert await invoke_result(FakeChatModel(scenario.fake)) == real


@pytest.mark.parametrize(("model", "num_predict"), [("chat_model", 400), ("rewrite_model", 64)])
async def test_request_sent_to_ollama(model: str, num_predict: int) -> None:
    simulated = SimulatedOllama(line("Olá"), DONE)

    await stream_events(getattr(simulated.providers(), model))

    [sent] = simulated.sent
    assert sent["model"] == "gemma4:12b"
    assert sent["think"] is False
    assert sent["stream"] is True
    assert sent["options"] == {"num_ctx": 8192, "num_predict": num_predict, "temperature": 0.1}
    assert [(m["role"], m["content"]) for m in sent["messages"]] == QUESTION


@pytest.mark.parametrize(
    ("path", "body", "call"),
    [
        ("/api/chat", DONE, lambda providers: providers.chat_model.ainvoke("Oi")),
        ("/api/chat", DONE, lambda providers: providers.rewrite_model.ainvoke("Oi")),
        (
            "/api/embed",
            b'{"embeddings": [[0.5]]}',
            lambda providers: providers.embeddings.aembed_query("Oi"),
        ),
        (
            "/api/tags",
            b'{"models": []}',
            lambda providers: providers.model_catalog.list_models(),
        ),
    ],
    ids=["chat", "rewrite", "embeddings", "catalog"],
)
async def test_connection_uses_settings_url_and_only_connect_timeout(
    path: str,
    body: bytes,
    call: Callable[[Providers], Awaitable[object]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OLLAMA_HOST", "http://192.0.2.1:1")
    simulated = SimulatedOllama(body)

    await call(simulated.providers())

    [request] = simulated.requests
    assert str(request.url) == f"http://127.0.0.1:9{path}"
    assert request.extensions["timeout"] == {
        "connect": 5,
        "read": None,
        "write": None,
        "pool": None,
    }


async def test_embeddings_and_catalog_against_simulated_ollama() -> None:
    embedding = SimulatedOllama(b'{"embeddings": [[0.5, 0.25]]}')
    catalog = SimulatedOllama(b'{"models": [{"model": "bge-m3:latest"}]}')

    assert await embedding.providers().embeddings.aembed_query("Oi") == [0.5, 0.25]
    assert embedding.sent[0]["model"] == "bge-m3"
    assert await catalog.providers().model_catalog.list_models() == ["bge-m3:latest"]


async def test_embeddings_and_catalog_raise_connection_error_when_ollama_is_down() -> None:
    providers = SimulatedOllama(error=httpx.ConnectError("refused")).providers()

    with pytest.raises(ConnectionError):
        await providers.embeddings.aembed_query("Oi")
    with pytest.raises(ConnectionError):
        await providers.model_catalog.list_models()


@pytest.mark.parametrize("call", [invoke_result, stream_events])
async def test_fake_without_script_fails_the_test_despite_except_exception(
    call: Callable[[BaseChatModel], Awaitable[object]],
) -> None:
    # As duas funções têm `except Exception` em volta da chamada, como o código da T6 e da T9.
    with pytest.raises(pytest.fail.Exception, match="sem roteiro"):
        await call(FakeChatModel())
