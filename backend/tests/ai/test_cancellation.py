"""Cancelar fecha a conexão com o Ollama. Servidor TCP e Uvicorn reais, tudo local."""

import asyncio
import json
import socket
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable
from contextlib import aclosing, asynccontextmanager, suppress
from typing import cast

import httpx
import pytest
import uvicorn
from fastapi import Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk

from support_api.ai.providers import create_providers
from tests.conftest import MakeApp, make_settings
from tests.fakes import ChatScript, FakeChatModel

TIMEOUT = 5


class HangingOllama:
    """Envia `chunks` pedaços, para de responder e registra quando o cliente fecha a conexão."""

    def __init__(self, chunks: int) -> None:
        self.chunks = chunks
        self.requested = asyncio.Event()
        self.closed = asyncio.Event()
        self.url = ""

    async def handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readuntil(b"\r\n\r\n")
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/x-ndjson\r\n\r\n")
        part = {"model": "m", "message": {"role": "assistant", "content": "Olá"}, "done": False}
        writer.write((json.dumps(part) + "\n").encode() * self.chunks)
        await writer.drain()
        self.requested.set()
        # O cliente fecha com RST, e não FIN, se ainda havia dados não lidos do lado dele.
        with suppress(ConnectionResetError):
            while await reader.read(1024):
                pass
        self.closed.set()
        writer.close()

    @asynccontextmanager
    async def running(self) -> AsyncIterator["HangingOllama"]:
        server = await asyncio.start_server(self.handle, "127.0.0.1", 0)
        self.url = f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}"
        try:
            yield self
        finally:
            # Sem `async with`: ele esperaria as conexões abertas, e um vazamento travaria o teste.
            server.close()


def open_stream(model: BaseChatModel) -> AsyncGenerator[AIMessageChunk]:
    # O LangChain anota AsyncIterator, mas devolve um gerador, que o aclosing exige.
    return cast(AsyncGenerator[AIMessageChunk], model.astream("Oi"))


async def within_timeout(awaitable: Awaitable[object]) -> None:
    await asyncio.wait_for(awaitable, TIMEOUT)


@asynccontextmanager
async def running_api(make_app: MakeApp, ollama_url: str) -> AsyncIterator[str]:
    """Uvicorn real com uma rota de streaming que existe só no teste."""
    settings = make_settings(ollama_base_url=ollama_url)
    app = make_app(settings=settings, providers=create_providers(settings))

    @app.post("/test/stream", response_class=EventSourceResponse)
    async def stream(request: Request) -> AsyncIterator[ServerSentEvent]:
        async with aclosing(open_stream(request.app.state.context.chat_model)) as chunks:
            async for item in chunks:
                yield ServerSentEvent(event="delta", data={"text": item.text})

    # O socket já aceita conexões antes de o Uvicorn terminar de subir.
    listener = socket.create_server(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    serving = asyncio.create_task(server.serve(sockets=[listener]))
    try:
        yield f"http://127.0.0.1:{listener.getsockname()[1]}"
    finally:
        server.should_exit = True
        await serving


@pytest.mark.parametrize("chunks", [0, 1])
async def test_client_disconnect_closes_ollama_connection(make_app: MakeApp, chunks: int) -> None:
    async with (
        HangingOllama(chunks).running() as ollama,
        running_api(make_app, ollama.url) as api_url,
        httpx.AsyncClient(trust_env=False) as client,
    ):
        async with client.stream("POST", f"{api_url}/test/stream") as response:
            assert response.status_code == 200
            await within_timeout(ollama.requested.wait())
            if chunks:
                assert await anext(response.aiter_lines()) == "event: delta"
            assert not ollama.closed.is_set()

        await within_timeout(ollama.closed.wait())


async def test_cancelling_while_waiting_closes_ollama_connection() -> None:
    async with HangingOllama(0).running() as ollama:
        model = create_providers(make_settings(ollama_base_url=ollama.url)).chat_model
        waiting = asyncio.ensure_future(anext(open_stream(model)))
        await within_timeout(ollama.requested.wait())

        waiting.cancel()

        with pytest.raises(asyncio.CancelledError):
            await waiting
        await within_timeout(ollama.closed.wait())


async def test_closing_between_chunks_closes_ollama_connection() -> None:
    async with HangingOllama(1).running() as ollama:
        model = create_providers(make_settings(ollama_base_url=ollama.url)).chat_model
        async with aclosing(open_stream(model)) as stream:
            assert (await anext(stream)).text == "Olá"

        await within_timeout(ollama.closed.wait())


async def test_fake_records_cancellation_and_closing() -> None:
    model = FakeChatModel(ChatScript(("a", "b"), first_delay=TIMEOUT), ChatScript(("a", "b")))

    waiting = asyncio.ensure_future(anext(open_stream(model)))
    await asyncio.sleep(0.01)
    waiting.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiting
    async with aclosing(open_stream(model)) as stream:
        await anext(stream)
    await asyncio.sleep(0.01)

    assert [call.outcome for call in model.calls] == ["cancelled", "closed"]
