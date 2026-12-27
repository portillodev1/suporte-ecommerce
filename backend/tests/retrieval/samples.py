"""Trechos com nota de cosseno conhecida em relação à pergunta."""

import math

from support_api.context import AppContext
from support_api.knowledge.models import KnowledgeChunk, to_document

QUESTION = "Como devolvo um produto?"
QUESTION_VECTOR = [1.0, 0.0]


def make_chunk(name: str) -> KnowledgeChunk:
    return KnowledgeChunk(
        id=f"{name}#prazo",
        document_id=name,
        title=f"Título de {name}",
        section="Prazo",
        text=f"Texto de {name}",
    )


def store_chunks(context: AppContext, scores: dict[str, float]) -> None:
    """Grava direto no armazenamento, sem o indexador. A nota é o cosseno com QUESTION_VECTOR."""
    for name, score in scores.items():
        document = to_document(make_chunk(name))
        context.vector_store.store[f"{name}#prazo"] = {
            "id": document.id,
            "vector": [score, math.sqrt(1 - score**2)],
            "text": document.page_content,
            "metadata": document.metadata,
        }
