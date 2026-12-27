"""Busca dos trechos mais próximos. Implementada na T5."""

from dataclasses import dataclass

from support_api.context import AppContext
from support_api.knowledge.models import KnowledgeChunk


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    chunk: KnowledgeChunk
    score: float


async def search(
    context: AppContext, question: str, min_score: float | None
) -> list[RetrievedChunk]:
    return []
