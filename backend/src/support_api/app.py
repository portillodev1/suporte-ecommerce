"""Montagem da aplicação."""

import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI

from support_api.ai.providers import Providers, create_providers
from support_api.chat.router import router as chat_router
from support_api.common.health import router as health_router
from support_api.common.problems import BodyLimitMiddleware, register_problem_handlers
from support_api.context import AppContext, create_context
from support_api.indexing.indexer import run_indexer
from support_api.knowledge.loader import load_knowledge_base
from support_api.knowledge.router import router as knowledge_router
from support_api.retrieval.router import router as retrieval_router
from support_api.settings import Settings

logger = logging.getLogger(__name__)

Indexer = Callable[[AppContext], Awaitable[None]]


def _log_indexer_failure(indexing: asyncio.Future[None]) -> None:
    if not indexing.cancelled() and (error := indexing.exception()):
        logger.error("A indexação parou com um erro não previsto.", exc_info=error)


def create_app(
    settings: Settings, providers: Providers | None = None, indexer: Indexer = run_indexer
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        knowledge = load_knowledge_base(settings.rag_knowledge_base_path)
        context = create_context(settings, providers or create_providers(settings), knowledge)
        app.state.context = context
        indexing = asyncio.ensure_future(indexer(context))
        indexing.add_done_callback(_log_indexer_failure)
        try:
            yield
        finally:
            indexing.cancel()
            await asyncio.wait({indexing})

    app = FastAPI(title="Suporte da Loja Exemplo", lifespan=lifespan)
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.chat_max_request_bytes)
    register_problem_handlers(app)
    app.include_router(health_router)
    app.include_router(knowledge_router)
    app.include_router(chat_router)
    if settings.environment == "development":
        app.include_router(retrieval_router)
    return app
