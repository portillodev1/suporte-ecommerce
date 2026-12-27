"""Leitor da base de conhecimento. Implementado na T3."""

from pathlib import Path

from support_api.knowledge.models import KnowledgeBase


def load_knowledge_base(path: Path) -> KnowledgeBase:
    return KnowledgeBase()
