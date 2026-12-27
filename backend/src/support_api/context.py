"""Objetos compartilhados pela aplicação."""

from dataclasses import dataclass

from fastapi import Request
from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import InMemoryVectorStore

from support_api.ai.providers import ModelCatalog, Providers
from support_api.common.readiness import Readiness
from support_api.knowledge.models import KnowledgeBase
from support_api.settings import Settings


@dataclass(slots=True)
class AppContext:
    settings: Settings
    readiness: Readiness
    knowledge: KnowledgeBase
    vector_store: InMemoryVectorStore
    embeddings: Embeddings
    chat_model: BaseChatModel
    rewrite_model: BaseChatModel
    model_catalog: ModelCatalog


def create_context(
    settings: Settings, providers: Providers, knowledge: KnowledgeBase
) -> AppContext:
    return AppContext(
        settings=settings,
        readiness=Readiness(),
        knowledge=knowledge,
        vector_store=InMemoryVectorStore(providers.embeddings),
        embeddings=providers.embeddings,
        chat_model=providers.chat_model,
        rewrite_model=providers.rewrite_model,
        model_catalog=providers.model_catalog,
    )


async def get_context(request: Request) -> AppContext:
    context: AppContext = request.app.state.context
    return context
