"""Corte do histórico (CHAT-09)."""

import pytest

from support_api.chat.history import trim_history
from support_api.common.requests import HistoryMessage
from tests.conftest import make_settings


def conversation(*contents: str) -> list[HistoryMessage]:
    """Mensagens alternadas, começando pelo cliente."""
    return [
        HistoryMessage(role="assistant" if index % 2 else "user", content=content)
        for index, content in enumerate(contents)
    ]


def trimmed(history: list[HistoryMessage], *, messages: int = 50, characters: int = 50) -> str:
    settings = make_settings(
        chat_max_history_messages=messages, chat_max_history_characters=characters
    )
    return " ".join(item.content for item in trim_history(history, settings))


@pytest.mark.parametrize(
    ("messages", "expected"),
    [(4, "a b c d"), (3, "c d"), (2, "c d"), (1, ""), (0, "")],
)
def test_keeps_most_recent_messages_starting_with_user(messages: int, expected: str) -> None:
    assert trimmed(conversation("a", "b", "c", "d"), messages=messages) == expected


@pytest.mark.parametrize(
    ("characters", "expected"), [(8, "aa bb cc dd"), (7, "cc dd"), (4, "cc dd")]
)
def test_character_limit_counts_from_the_end(characters: int, expected: str) -> None:
    assert trimmed(conversation("aa", "bb", "cc", "dd"), characters=characters) == expected


def test_stops_at_first_message_that_does_not_fit() -> None:
    # "a" caberia, mas pular uma mensagem do meio deixaria a conversa sem sentido.
    assert trimmed(conversation("a", "b", "x" * 60, "c", "d", "e")) == "d e"


def test_last_message_above_limit_drops_whole_history() -> None:
    assert trimmed(conversation("a", "b", "x" * 51)) == ""


def test_empty_history_stays_empty() -> None:
    assert trimmed([]) == ""
