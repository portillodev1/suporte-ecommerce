"""O cliente cancela e a chamada à LLM para, na resposta ou na reescrita (CHAT-16)."""

import asyncio
import gc
import logging
import re
import socket
from collections.abc import AsyncGenerator, AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import cast

import httpx
import pytest
import uvicorn
from fastapi import Request
from fastapi.sse import ServerSentEvent
from langchain_core.language_models import BaseChatModel
from starlette.types import Message

from support_api.ai.providers import create_providers
from support_api.chat.router import open_answer
from support_api.chat.service import log_question, stream_answer
from support_api.common.requests import ChatRequest
from support_api.context import AppContext
from support_api.retrieval.retriever import RetrievedChunk
from tests.ai.test_cancellation import TIMEOUT, HangingOllama, within_timeout
from tests.conftest import MakeApp, MakeContext, make_settings
from tests.fakes import ChatScript, FakeChatModel, FakeEmbeddings, make_providers
from tests.retrieval.samples import QUESTION, make_chunk, store_chunks


@asynccontextmanager
async def running_api(
    make_app: MakeApp,
    model: BaseChatModel,
    *,
    rewrite_model: BaseChatModel | None = None,
    embeddings: FakeEmbeddings | None = None,
    path: str = "/api/chat",
) -> AsyncIterator[str]:
    async def indexer(context: AppContext) -> None:
        store_chunks(context, {"devolucao": 0.8})
        context.readiness.mark_ready()

    app = make_app(
        providers=make_providers(
            chat_model=model, rewrite_model=rewrite_model, embeddings=embeddings
        ),
        indexer=indexer,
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


def connected_request() -> Request:
    """Requisição de um cliente que nunca desconecta."""

    async def receive() -> Message:
        await asyncio.Event().wait()
        raise AssertionError("inalcançável")

    return Request({"type": "http"}, receive)


async def wait_until(condition: Callable[[], bool]) -> None:
    for _ in range(TIMEOUT * 100):
        if condition():
            return
        await asyncio.sleep(0.01)
    pytest.fail("A condição não foi atingida no prazo")


def assert_single_info(caplog: pytest.LogCaptureFixture, line: str) -> None:
    names = ("support_api", "uvicorn", "asyncio")
    records = [r for r in caplog.records if r.name.startswith(names) and r.levelno > logging.DEBUG]
    assert [r.levelno for r in records] == [logging.INFO]
    assert re.fullmatch(line, records[0].getMessage())


def assert_only_cancelled_was_logged(caplog: pytest.LogCaptureFixture) -> None:
    line = r"Pergunta encerrada: resultado=cancelled duracao=\d+\.\ds trechos=1"
    assert_single_info(caplog, line)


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


FOLLOW_UP = {"message": "e se for presente?", "history": [{"role": "user", "content": QUESTION}]}
CANCELLED_LINE = r"Pergunta encerrada: resultado=cancelled duracao=\d+\.\ds trechos=0"


@pytest.mark.parametrize(
    ("path", "line"),
    [
        ("/api/chat", CANCELLED_LINE),
        ("/api/dev/search", "O cliente desconectou antes da resposta"),
    ],
)
async def test_client_disconnect_during_the_rewrite_cancels_it(
    make_app: MakeApp, caplog: pytest.LogCaptureFixture, path: str, line: str
) -> None:
    """A resposta ainda não começou, e o FastAPI não avisa a rota sozinho."""
    caplog.set_level(logging.INFO, "support_api")
    model = FakeChatModel()
    rewrite_model = FakeChatModel(ChatScript(("a",), first_delay=60))
    async with (
        running_api(make_app, model, rewrite_model=rewrite_model, path=path) as url,
        httpx.AsyncClient(trust_env=False) as client,
    ):
        sending = asyncio.create_task(client.post(url, json=FOLLOW_UP))
        await wait_until(lambda: bool(rewrite_model.calls))
        sending.cancel()

        await wait_until(lambda: rewrite_model.calls[0].outcome != "running")
        await wait_until(lambda: bool(caplog.records))

    assert rewrite_model.calls[0].outcome == "cancelled"
    assert model.calls == []
    assert_single_info(caplog, line)


async def test_client_disconnect_during_the_search_cancels_it(
    make_app: MakeApp, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "support_api")
    model = FakeChatModel()
    embeddings = FakeEmbeddings(delay=60)
    async with (
        running_api(make_app, model, embeddings=embeddings) as url,
        httpx.AsyncClient(trust_env=False) as client,
    ):
        sending = asyncio.create_task(client.post(url, json={"message": QUESTION}))
        await wait_until(lambda: bool(embeddings.texts))
        sending.cancel()

        await wait_until(lambda: bool(caplog.records))

    assert model.calls == []
    assert_single_info(caplog, CANCELLED_LINE)


async def test_closing_while_an_event_is_being_sent_closes_the_model(
    make_context: MakeContext, caplog: pytest.LogCaptureFixture
) -> None:
    """A outra forma de cancelar: `GeneratorExit` com o gerador parado no `yield`."""
    caplog.set_level(logging.INFO, "support_api")
    model = FakeChatModel(ChatScript(("a", "b")))
    context = make_context(providers=make_providers(chat_model=model))
    chunks = [RetrievedChunk(make_chunk("devolucao"), 0.8)]
    with log_question() as record:
        record.chunks = len(chunks)
        events = stream_answer(context, ChatRequest(QUESTION, ()), chunks, record)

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
        open_answer(connected_request(), ChatRequest(QUESTION, ()), context),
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


async def test_leaving_before_the_first_event_is_still_logged(
    make_context: MakeContext, caplog: pytest.LogCaptureFixture
) -> None:
    """A resposta foi aberta, mas o gerador nem começou: a linha não pode depender dele."""
    caplog.set_level(logging.INFO, "support_api")
    context = make_context()
    store_chunks(context, {"devolucao": 0.8})
    dependency = cast(
        AsyncGenerator[AsyncGenerator[ServerSentEvent]],
        open_answer(connected_request(), ChatRequest(QUESTION, ()), context),
    )

    await anext(dependency)
    await dependency.aclose()

    assert_only_cancelled_was_logged(caplog)


async def test_leaving_during_a_small_talk_reply_is_logged_as_cancelled(
    make_context: MakeContext, caplog: pytest.LogCaptureFixture
) -> None:
    """CHAT-18: o resultado só vira `answered` depois que o texto foi enviado."""
    caplog.set_level(logging.INFO, "support_api")
    dependency = cast(
        AsyncGenerator[AsyncGenerator[ServerSentEvent]],
        open_answer(connected_request(), ChatRequest("oi", ()), make_context()),
    )

    events = await anext(dependency)
    assert (await anext(events)).event == "delta"
    await dependency.aclose()

    assert_single_info(caplog, CANCELLED_LINE)
