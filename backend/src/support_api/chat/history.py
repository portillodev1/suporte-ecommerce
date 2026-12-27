"""Corte do histórico que vai para a LLM."""

from collections.abc import Sequence

from support_api.chat.small_talk import small_talk_reply
from support_api.common.requests import HistoryMessage
from support_api.settings import Settings


def trim_history(history: Sequence[HistoryMessage], settings: Settings) -> list[HistoryMessage]:
    """Mantém as mensagens mais recentes que cabem nos limites, começando sempre em `user`.

    Cumprimentos ficam de fora: não têm assunto e tomariam o lugar de uma pergunta.
    """
    history = _without_small_talk(history)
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


def _without_small_talk(history: Sequence[HistoryMessage]) -> list[HistoryMessage]:
    """Tira cada cumprimento do cliente e tudo o que o assistente disse até a próxima mensagem dele.

    Só um histórico forjado traz mais de uma resposta.
    """
    kept: list[HistoryMessage] = []
    skip_reply = False
    for message in history:
        if message.role == "user":
            skip_reply = small_talk_reply(message.content) is not None
        if not skip_reply:
            kept.append(message)
    return kept
