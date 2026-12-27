"""O proxy do terminal não recebe as conversas. Servidores TCP reais, tudo local."""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Any

import pytest

from support_api.ai.providers import Providers, create_providers
from tests.conftest import make_settings

RESPONSES: dict[str, dict[str, Any]] = {
    "/api/chat": {"message": {"role": "assistant", "content": "Olá"}, "done": True},
    "/api/embed": {"embeddings": [[0.5, 0.25]]},
    "/api/tags": {"models": []},
}
CALLS: dict[str, Callable[[Providers], Awaitable[object]]] = {
    "/api/chat": lambda providers: providers.chat_model.ainvoke("Oi"),
    "/api/embed": lambda providers: providers.embeddings.aembed_query("Oi"),
    "/api/tags": lambda providers: providers.model_catalog.list_models(),
}


class RecordingServer:
    """Responde como o Ollama e guarda os alvos pedidos. Também faz o papel do proxy."""

    def __init__(self) -> None:
        self.targets: list[str] = []
        self.url = ""

    async def handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        head = (await reader.readuntil(b"\r\n\r\n")).decode().lower()
        if "content-length: " in head:
            await reader.readexactly(int(head.split("content-length: ")[1].split("\r\n")[0]))
        target = head.split(" ")[1]
        self.targets.append(target)
        path = next(path for path in RESPONSES if target.endswith(path))
        body = json.dumps(RESPONSES[path]).encode()
        writer.write(
            b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: %d\r\n\r\n" % len(body)
        )
        writer.write(body)
        await writer.drain()
        writer.close()

    @asynccontextmanager
    async def running(self) -> AsyncIterator["RecordingServer"]:
        server = await asyncio.start_server(self.handle, "127.0.0.1", 0)
        self.url = f"http://127.0.0.1:{server.sockets[0].getsockname()[1]}"
        try:
            yield self
        finally:
            # Sem `async with`: ele esperaria as conexões abertas, e um vazamento travaria o teste.
            server.close()


@pytest.mark.parametrize("path", CALLS)
async def test_terminal_proxy_is_ignored(path: str, monkeypatch: pytest.MonkeyPatch) -> None:
    async with RecordingServer().running() as proxy, RecordingServer().running() as ollama:
        for name in ("NO_PROXY", "no_proxy"):
            monkeypatch.delenv(name, raising=False)
        for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
            monkeypatch.setenv(name, proxy.url)

        await CALLS[path](create_providers(make_settings(ollama_base_url=ollama.url)))

    assert proxy.targets == []
    assert ollama.targets == [path]
