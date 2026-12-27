"""O cliente cancela e a chamada à LLM para, na resposta ou na reescrita (CHAT-16)."""

import asyncio
import gc
import logging
import socket
from collections.abc import AsyncGenerator, AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import cast

import httpx
import pytest
import uvicorn
from fastapi.sse import ServerSentEvent
from langchain_core.language_models import BaseChatModel

from support_api.ai.providers import create_providers
from support_api.chat.router import open_answer
from support_api.chat.service import stream_answer
from support_api.common.requests import ChatRequest
from support_api.context import AppContext
from support_api.retrieval.retriever import RetrievedChunk
from tests.ai.test_cancellation import TIMEOUT, HangingOllama, within_timeout
from tests.conftest import MakeApp, MakeContext, make_settings
from tests.fakes import ChatScript, FakeChatModel, make_providers
from tests.retrieval.samples import QUESTION, make_chunk, store_chunks


@asynccontextmanager
async def running_api(
    make_app: MakeApp,
    model: BaseChatModel,
    *,
    rewrite_model: BaseChatModel | None = None,
    path: str = "/api/chat",
) -> AsyncIterator[str]:
    async def indexer(context: AppContext) -> None:
        store_chunks(context, {"devolucao": 0.8})
        context.readiness.mark_ready()

    app = make_app(
        providers=make_providers(chat_model=model, rewrite_model=rewrite_model), indexer=indexer
    )
    listener = socket.create_server(("127.0.0.1", 0))
    config = uvicorn.Config(app, log_level="warning", log_config=None)
    server = uvicorn.Server(config)
    serving = asyncio.create_task(server.serve(sockets=[listener]))
    try:
        yield f"http://127.0.0.1:{listener.getsockname()[1]}{path}"
    finally:
        server.should_exit = True
        await serving


async def wait_until(condition: Callable[[], bool]) -> None:
    for _ in range(TIMEOUT * 100):
        if condition():
            return
        await asyncio.sleep(0.01)
    pytest.fail("A condição não foi atingida no prazo")


def assert_only_cancelled_was_logged(caplog: pytest.LogCaptureFixture) -> None:
    names = ("support_api", "uvicorn", "asyncio")
    records = [r for r in caplog.records if r.name.startswith(names) and r.levelno > logging.DEBUG]
    assert [r.levelno for r in records] == [logging.INFO]
    assert "resultado=cancelled" in records[0].getMessage()


@pytest.mark.parametrize(
    "script",
    [ChatScript(("a", "b"), first_delay=60), ChatScript(("a", "b"), chunk_delay=60)],
    ids=["before_first_text", "between_texts"],
)
async def test_client_disconnect_cancels_the_model(
    make_app: MakeApp, caplog: pytest.LogCaptureFixture, script: ChatScript
) -> None:
    caplog.set_level(logging.INFO, "support_api")
    model = FakeChatModel(script)
    async with running_api(make_app, model) as url, httpx.AsyncClient(trust_env=False) as client:
        async with client.stream("POST", url, json={"message": QUESTION}) as response:
            assert response.status_code == 200
            await wait_until(lambda: bool(model.calls))
            if not script.first_delay:
                assert await anext(response.aiter_lines()) == "event: delta"
            assert [call.outcome for call in model.calls] == ["running"]

        await wait_until(lambda: model.calls[0].outcome != "running" and bool(caplog.records))

    assert model.calls[0].outcome == "cancelled"
    assert_only_cancelled_was_logged(caplog)


async def test_disconnect_while_texts_arrive_faster_than_they_are_sent(
    make_app: MakeApp, caplog: pytest.LogCaptureFixture
) -> None:
    """O gerador está parado no `yield`, sem espera da LLM que receba o cancelamento."""
    caplog.set_level(logging.INFO, "support_api")
    model = FakeChatModel(ChatScript(("a",) * 20_000))
    async with running_api(make_app, model) as url, httpx.AsyncClient(trust_env=False) as client:
        async with client.stream("POST", url, json={"message": QUESTION}) as response:
            assert await anext(response.aiter_lines()) == "event: delta"

        await wait_until(lambda: model.calls[0].outcome != "running" and bool(caplog.records))
        gc.collect()  # Um gerador esquecido só reclama no log quando o coletor passa.
        await asyncio.sleep(0.05)

    assert model.calls[0].outcome in ("cancelled", "closed")
    assert_only_cancelled_was_logged(caplog)


@pytest.mark.parametrize("chunks", [0, 1])
async def test_client_disconnect_closes_the_ollama_connection(
    make_app: MakeApp, chunks: int
) -> None:
    async with HangingOllama(chunks).running() as ollama:
        model = create_providers(make_settings(ollama_base_url=ollama.url)).chat_model
        async with (
            running_api(make_app, model) as url,
            httpx.AsyncClient(trust_env=False) as client,
        ):
            async with client.stream("POST", url, json={"message": QUESTION}) as response:
                await within_timeout(ollama.requested.wait())
                if chunks:
                    assert await anext(response.aiter_lines()) == "event: delta"
                assert not ollama.closed.is_set()

            await within_timeout(ollama.closed.wait())


@pytest.mark.parametrize("path", ["/api/chat", "/api/dev/search"])
async def test_client_disconnect_during_the_rewrite_cancels_it(
    make_app: MakeApp, caplog: pytest.LogCaptureFixture, path: str
) -> None:
    """A resposta ainda não começou, e o FastAPI não avisa a rota sozinho."""
    caplog.set_level(logging.INFO, "support_api")
    body = {"message": "e se for presente?", "history": [{"role": "user", "content": QUESTION}]}
    model = FakeChatModel()
    rewrite_model = FakeChatModel(ChatScript(("a",), first_delay=60))
    async with (
        running_api(make_app, model, rewrite_model=rewrite_model, path=path) as url,
        httpx.AsyncClient(trust_env=False) as client,
    ):
        sending = asyncio.create_task(client.post(url, json=body))
        await wait_until(lambda: bool(rewrite_model.calls))
        sending.cancel()

        await wait_until(lambda: rewrite_model.calls[0].outcome != "running")
        await wait_until(lambda: bool(caplog.records))

    assert rewrite_model.calls[0].outcome == "cancelled"
    assert model.calls == []
    assert [(r.levelno, r.getMessage()) for r in caplog.records if r.name != "httpx"] == [
        (logging.INFO, "O cliente desconectou antes da resposta")
    ]


async def test_closing_while_an_event_is_being_sent_closes_the_model(
    make_context: MakeContext, caplog: pytest.LogCaptureFixture
) -> None:
    """A outra forma de cancelar: `GeneratorExit` com o gerador parado no `yield`."""
    caplog.set_level(logging.INFO, "support_api")
    model = FakeChatModel(ChatScript(("a", "b")))
    context = make_context(providers=make_providers(chat_model=model))
    events = stream_answer(
        context, ChatRequest(QUESTION, ()), [RetrievedChunk(make_chunk("devolucao"), 0.8)]
    )

    assert (await anext(events)).data == {"text": "a"}
    await events.aclose()
    await wait_until(lambda: model.calls[0].outcome != "running")

    assert model.calls[0].outcome == "closed"
    assert_only_cancelled_was_logged(caplog)


async def test_closing_the_dependency_closes_the_model(
    make_context: MakeContext, caplog: pytest.LogCaptureFixture
) -> None:
    """O FastAPI fecha só a dependência: ela precisa fechar a resposta, sem esperar o coletor."""
    caplog.set_level(logging.INFO, "support_api")
    model = FakeChatModel(ChatScript(("a", "b")))
    context = make_context(providers=make_providers(chat_model=model))
    store_chunks(context, {"devolucao": 0.8})
    # O FastAPI pede a anotação AsyncIterator, mas a dependência é um gerador, que tem `aclose`.
    dependency = cast(
        AsyncGenerator[AsyncGenerator[ServerSentEvent]],
        open_answer(ChatRequest(QUESTION, ()), context),
    )

    # `events` fica referenciado até o fim, para o coletor não fechar o gerador no lugar dela.
    events = await anext(dependency)
    assert (await anext(events)).data == {"text": "a"}
    await dependency.aclose()
    await wait_until(lambda: model.calls[0].outcome != "running")

    assert model.calls[0].outcome == "closed"
    assert_only_cancelled_was_logged(caplog)
    with pytest.raises(StopAsyncIteration):
        await anext(events)
