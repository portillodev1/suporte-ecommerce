"""Base comum dos testes. Nenhum teste acessa o Ollama real nem a rede externa."""

import asyncio
import os
import socket
from collections.abc import Iterator
from typing import Any, Protocol

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from support_api.ai.providers import Providers
from support_api.app import Indexer, create_app
from support_api.context import AppContext, create_context
from support_api.knowledge.models import KnowledgeBase
from support_api.settings import Settings
from tests.fakes import make_providers

OLLAMA_PORT = 11434
LOCAL_HOSTS = {None, "", "localhost", "127.0.0.1", "::1"}


def _check_address(host: object, port: object) -> None:
    if isinstance(host, bytes):
        host = host.decode()
    if host not in LOCAL_HOSTS or str(port) == str(OLLAMA_PORT):
        # pytest.fail lança BaseException: um `except Exception` do código não a esconde.
        pytest.fail(f"Teste tentou acessar a rede: {host}:{port}")


@pytest.fixture(scope="session", autouse=True)
def _block_network() -> Iterator[None]:
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_getaddrinfo = socket.getaddrinfo

    def connect(self: socket.socket, address: Any) -> None:
        if self.family != socket.AF_UNIX:
            _check_address(address[0], address[1])
        real_connect(self, address)

    def connect_ex(self: socket.socket, address: Any) -> int:
        if self.family != socket.AF_UNIX:
            _check_address(address[0], address[1])
        return real_connect_ex(self, address)

    def getaddrinfo(host: Any, port: Any, *args: Any, **kwargs: Any) -> Any:
        _check_address(host, port)
        return real_getaddrinfo(host, port, *args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(socket.socket, "connect", connect)
        patch.setattr(socket.socket, "connect_ex", connect_ex)
        patch.setattr(socket, "getaddrinfo", getaddrinfo)
        yield


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(os.environ):
        if name.upper().startswith("SUPPORT_"):
            monkeypatch.delenv(name)


def make_settings(**overrides: Any) -> Settings:
    """Configuração sem ler `.env`, com o Ollama em uma porta que não responde."""
    return Settings(_env_file=None, **{"ollama_base_url": "http://127.0.0.1:9", **overrides})


async def idle_indexer(context: AppContext) -> None:
    await asyncio.Event().wait()


async def ready_indexer(context: AppContext) -> None:
    context.readiness.mark_ready()


class MakeApp(Protocol):
    def __call__(
        self,
        *,
        settings: Settings | None = None,
        providers: Providers | None = None,
        ready: bool = False,
        indexer: Indexer | None = None,
    ) -> FastAPI: ...


class MakeContext(Protocol):
    def __call__(
        self,
        *,
        settings: Settings | None = None,
        providers: Providers | None = None,
        knowledge: KnowledgeBase | None = None,
    ) -> AppContext: ...


@pytest.fixture
def make_app() -> MakeApp:
    """Aplicação com fakes. O indexador do teste só decide a prontidão, salvo se `indexer` vier."""

    def factory(
        *,
        settings: Settings | None = None,
        providers: Providers | None = None,
        ready: bool = False,
        indexer: Indexer | None = None,
    ) -> FastAPI:
        return create_app(
            settings or make_settings(),
            providers or make_providers(),
            indexer or (ready_indexer if ready else idle_indexer),
        )

    return factory


@pytest.fixture
def make_context() -> MakeContext:
    """Contexto com fakes, para testar indexação e busca sem subir a aplicação."""

    def factory(
        *,
        settings: Settings | None = None,
        providers: Providers | None = None,
        knowledge: KnowledgeBase | None = None,
    ) -> AppContext:
        return create_context(
            settings or make_settings(), providers or make_providers(), knowledge or KnowledgeBase()
        )

    return factory


@pytest.fixture
def client(make_app: MakeApp) -> Iterator[TestClient]:
    with TestClient(make_app()) as test_client:
        yield test_client
