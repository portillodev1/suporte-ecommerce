"""Indexação em segundo plano: verifica o Ollama, gera embeddings e marca a prontidão."""

import asyncio
import logging
import time

import httpx

from support_api.common.readiness import NotReadyReason
from support_api.context import AppContext
from support_api.knowledge.models import to_document

logger = logging.getLogger(__name__)

# O cliente do Ollama não tem prazo de leitura. Listar modelos é imediato quando ele está saudável.
_CATALOG_TIMEOUT_SECONDS = 5
_CONNECTION_ERRORS = (ConnectionError, httpx.TransportError)


class _IndexingError(Exception):
    """Falha prevista, com o que mostrar em /health/ready."""

    def __init__(self, reason: NotReadyReason, message: str, command: str | None = None) -> None:
        super().__init__(message)
        self.reason = reason
        self.message = message
        self.command = command


async def run_indexer(context: AppContext) -> None:
    """Tenta até conseguir. O cancelamento sempre propaga."""
    last_failure: tuple[str, type[Exception]] | None = None
    while True:
        try:
            await _check_models(context)
            await _index_chunks(context)
        except Exception as error:
            if isinstance(error, _IndexingError):
                failure = error
            else:
                failure = _IndexingError(
                    "indexing_failed", "A indexação falhou. Veja o log da API."
                )
            context.readiness.mark_not_ready(failure.reason, failure.message, failure.command)
            if last_failure != (failure.message, type(error)):
                last_failure = (failure.message, type(error))
                logger.warning(
                    "%s Nova tentativa a cada %s s.",
                    failure.message,
                    context.settings.ollama_retry_seconds,
                    exc_info=None if failure is error else error,
                )
        else:
            context.readiness.mark_ready()
            return
        await asyncio.sleep(context.settings.ollama_retry_seconds)


async def _check_models(context: AppContext) -> None:
    try:
        async with asyncio.timeout(_CATALOG_TIMEOUT_SECONDS):
            installed = await context.model_catalog.list_models()
    except (*_CONNECTION_ERRORS, TimeoutError) as error:
        raise _ollama_unavailable() from error

    settings = context.settings
    # dict.fromkeys: o mesmo modelo pode estar nas duas variáveis.
    configured = dict.fromkeys((settings.ollama_chat_model, settings.ollama_embedding_model))
    missing = [name for name in configured if _with_tag(name) not in installed]
    if missing:
        names = " e ".join(missing)
        raise _IndexingError(
            "model_missing",
            f"O modelo {names} não está instalado."
            if len(missing) == 1
            else f"Os modelos {names} não estão instalados.",
            " && ".join(f"ollama pull {name}" for name in missing),
        )


async def _index_chunks(context: AppContext) -> None:
    documents = [to_document(chunk) for chunk in context.knowledge.chunks]
    started = time.perf_counter()
    try:
        async with asyncio.timeout(context.settings.ollama_embedding_timeout_seconds):
            # Grava só depois de gerar tudo e regrava por id: repetir não duplica.
            await context.vector_store.aadd_documents(
                documents, ids=[chunk.id for chunk in context.knowledge.chunks]
            )
    except _CONNECTION_ERRORS as error:
        raise _ollama_unavailable() from error
    except TimeoutError as error:
        raise _IndexingError(
            "indexing_failed", "A geração dos embeddings passou do tempo limite."
        ) from error
    logger.info(
        "Indexação concluída: %d trechos em %.1f s.", len(documents), time.perf_counter() - started
    )


def _ollama_unavailable() -> _IndexingError:
    return _IndexingError("ollama_unavailable", "O Ollama não está respondendo.", "ollama serve")


def _with_tag(name: str) -> str:
    # O `:` antes da última barra é a porta do registro, não a tag.
    return name if ":" in name.rpartition("/")[2] else f"{name}:latest"
