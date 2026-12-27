"""Busca dos trechos mais próximos da pergunta."""

import asyncio
import logging
from dataclasses import dataclass

from support_api.common.problems import ProblemError
from support_api.context import AppContext
from support_api.knowledge.models import KnowledgeChunk, from_document

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    chunk: KnowledgeChunk
    score: float


class RetrievalError(ProblemError):
    """O embedding da pergunta falhou ou estourou o tempo. Sem tratamento, vira 503."""

    def __init__(self) -> None:
        super().__init__(
            503,
            "ollama_unavailable",
            "Atendimento indisponível",
            "O atendimento está indisponível no momento. Tente de novo em instantes.",
        )


async def search(
    context: AppContext, question: str, min_score: float | None
) -> list[RetrievedChunk]:
    """Devolve até `rag_top_k` trechos, do mais próximo ao menos. `None` desliga a nota mínima."""
    vector = await _embed(context, question)
    matches = context.vector_store.similarity_search_with_score_by_vector(
        vector, k=context.settings.rag_top_k
    )
    return [
        RetrievedChunk(from_document(document), score)
        for document, score in matches
        if min_score is None or score >= min_score
    ]


async def _embed(context: AppContext, question: str) -> list[float]:
    try:
        async with asyncio.timeout(context.settings.ollama_embedding_timeout_seconds):
            return await context.embeddings.aembed_query(question)
    except Exception as error:
        # Cada provedor falha com exceções próprias. O log leva só o tipo, nunca a pergunta.
        logger.warning("O embedding da pergunta falhou: %s", type(error).__name__)
        raise RetrievalError from error
