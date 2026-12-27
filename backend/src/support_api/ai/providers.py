"""Provedores de IA: único lugar que conhece o Ollama."""

from dataclasses import dataclass
from typing import Protocol

import httpx
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama, OllamaEmbeddings
from ollama import AsyncClient

from support_api.settings import Settings

_REWRITE_MAX_TOKENS = 64


class ModelCatalog(Protocol):
    async def list_models(self) -> list[str]:
        """Nomes instalados, com tag."""
        ...


class OllamaModelCatalog:
    def __init__(self, client: AsyncClient) -> None:
        self._client = client

    async def list_models(self) -> list[str]:
        response = await self._client.list()
        return [item.model for item in response.models if item.model]


@dataclass(frozen=True, slots=True)
class Providers:
    embeddings: Embeddings
    chat_model: BaseChatModel
    rewrite_model: BaseChatModel
    model_catalog: ModelCatalog


def create_providers(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> Providers:
    """Cria os provedores. `transport` existe para os testes simularem o Ollama."""
    base_url = str(settings.ollama_base_url)
    # Sem prazo de leitura: o tempo total é controlado com asyncio por quem chama.
    timeout = httpx.Timeout(None, connect=5)
    client_kwargs = {"timeout": timeout, "trust_env": False}

    def chat_model(max_tokens: int) -> ChatOllama:
        return ChatOllama(
            model=settings.ollama_chat_model,
            base_url=base_url,
            reasoning=False,
            num_ctx=settings.ollama_context_length,
            num_predict=max_tokens,
            temperature=settings.ollama_temperature,
            client_kwargs=client_kwargs,
            async_client_kwargs={"transport": transport},
        )

    return Providers(
        embeddings=OllamaEmbeddings(
            model=settings.ollama_embedding_model,
            base_url=base_url,
            client_kwargs=client_kwargs,
            async_client_kwargs={"transport": transport},
        ),
        chat_model=chat_model(settings.ollama_max_output_tokens),
        rewrite_model=chat_model(_REWRITE_MAX_TOKENS),
        model_catalog=OllamaModelCatalog(
            AsyncClient(base_url, timeout=timeout, trust_env=False, transport=transport)
        ),
    )
