"""Corte do histórico que vai para a LLM."""

from collections.abc import Sequence

from support_api.common.requests import HistoryMessage
from support_api.settings import Settings


def trim_history(history: Sequence[HistoryMessage], settings: Settings) -> list[HistoryMessage]:
    """Mantém as mensagens mais recentes que cabem nos limites, começando sempre em `user`."""
    start = len(history)
    characters = 0
    while start > 0 and len(history) - start < settings.chat_max_history_messages:
        characters += len(history[start - 1].content)
        if characters > settings.chat_max_history_characters:
            break
        start -= 1
    while start < len(history) and history[start].role != "user":
        start += 1
    return list(history[start:])
