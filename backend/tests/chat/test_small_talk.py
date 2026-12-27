"""Cumprimentos, agradecimentos e despedidas sem busca nem LLM (CHAT-18)."""

import json
import logging
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from support_api.chat.small_talk import (
    CLOSING_REPLY,
    GREETING_REPLY,
    PHRASES,
    small_talk_reply,
    split_words,
)
from support_api.knowledge.loader import load_knowledge_base
from tests.chat.test_chat import (
    ANSWER,
    ANSWERED,
    DELTAS,
    URL,
    ask,
    assert_problem,
    logged_questions,
    read_events,
)
from tests.conftest import MakeApp
from tests.fakes import ChatScript, FakeChatModel, FakeEmbeddings
from tests.retrieval.samples import QUESTION

REPOSITORY = Path(__file__).parents[3]

GREETINGS = [
    "oi",
    "OI!!!",
    "olá, bom dia",
    "ola\u0301",  # Acento como caractere separado.
    "  Boa   tarde \n",
    "oi,tudo bem?",
    "Oi, tudo bem com você? 😊",
    "👋🏽 e aí, bom dia ❤️",
    "oi oi",
    "oi gente, tudo bem?",
    "opa, blz??",
    "oiii",
    "Bom diaa",
    "boa noiteee",
    "eae",
    "salve",
]
CLOSINGS = [
    "obrigada!",
    "Obrigado.",
    "OBRIGADA 🙏🏾",
    "muito obrigada pela ajuda",
    "blz vlw",
    "valeu",
    "ok, obrigada",
    "não, obrigado",
    "entendi, muito obrigada!",
    "era só isso, obrigada",
    "tchau",
    "até logo",
    "obrigada e tchau",
    "obrigada, bom dia",
    "oi, obrigada",
    "tchau, até amanhã",
    "obrigada, tudo bem? tchau",
    "obrigadaaa",
    "vlwww",
    "brigada",
    "brigadão",
    "era só issooo, obrigada",
]
NORMAL_FLOW = [
    "oi, qual o prazo de troca?",
    "obrigada, e o frete?",
    "obrigada, mas não ajudou",
    "obrigado a pagar o frete?",
    "bom dia, meu pedido não chegou",
    "valeu a pena?",
    "tchau 123",
    "oitenta",
    "não",
    "sim",
    "ok",
    "blz",
    "beleza",
    "tudo bem",
    "entendi",
    "sim, ok",
    "por enquanto",
    "e aí?",
    "até amanhã?",
    "até quando?",
    "👍",
    "?!",
    "",
    "oi привет",
    "oi, não",
    "obrigada, mas?",
    "obrigada, quanto?",
    "obrigada, mas",
    "obrigada, quanto",
    "oi, é gente?",
    "oi é gente",
    "bom dia, até amanhã?",
    "obrigada, só isso?",
    "oi, tudo bem? é só isso?",
    "oi?",
    "oi, blz, até amanhã\uff1f",
    "obrigada, só iso",
    "obrigada, voo",
]
SUBJECT = {"role": "user", "content": "qual o prazo de devolução?"}
SUBJECT_ANSWER = {"role": "assistant", "content": "Até 7 dias corridos."}
THANKS = {"role": "user", "content": "obrigada!"}
THANKS_ANSWER = {"role": "assistant", "content": CLOSING_REPLY}


@pytest.mark.parametrize("message", GREETINGS)
def test_greeting_invites_a_question(message: str) -> None:
    assert small_talk_reply(message) == GREETING_REPLY


@pytest.mark.parametrize("message", CLOSINGS)
def test_thanks_or_goodbye_closes_the_conversation(message: str) -> None:
    assert small_talk_reply(message) == CLOSING_REPLY


@pytest.mark.parametrize("message", NORMAL_FLOW)
def test_any_other_message_is_not_small_talk(message: str) -> None:
    assert small_talk_reply(message) is None


def test_listed_phrases_can_be_matched() -> None:
    """Uma frase da lista com acento, maiúscula ou letra repetida nunca seria encontrada."""
    assert [" ".join(split_words(phrase)) for phrase in PHRASES] == list(PHRASES)


def test_no_question_of_the_eval_or_the_faq_is_small_talk() -> None:
    evaluation = json.loads((REPOSITORY / "eval/perguntas.json").read_text(encoding="utf-8"))
    base = load_knowledge_base(REPOSITORY / "knowledge-base")
    asked = [item["question"] for item in evaluation["questions"]]
    listed = [item.question for item in base.faq]

    assert asked
    assert listed
    assert [text for text in (*asked, *listed) if small_talk_reply(text)] == []


@pytest.mark.parametrize(
    ("message", "reply"), [("Oi!", GREETING_REPLY), ("obrigada!", CLOSING_REPLY)]
)
@pytest.mark.parametrize("history", [[], [SUBJECT, SUBJECT_ANSWER]], ids=["first", "later"])
def test_small_talk_is_answered_without_search_or_model(
    make_app: MakeApp,
    caplog: pytest.LogCaptureFixture,
    message: str,
    reply: str,
    history: list[dict[str, str]],
) -> None:
    """CHAT-17 e CHAT-18. Os modelos falsos sem roteiro falham o teste se forem chamados."""
    caplog.set_level(logging.INFO, "support_api")
    model, rewrite_model, embeddings = FakeChatModel(), FakeChatModel(), FakeEmbeddings()

    response = ask(
        make_app,
        model,
        body={"message": message, "history": history},
        embeddings=embeddings,
        rewrite_model=rewrite_model,
    )

    done = ("done", {"outcome": "answered", "sources": []})
    assert read_events(response) == [("delta", {"text": reply}), done]
    assert (model.calls, rewrite_model.calls, embeddings.texts) == ([], [], [])
    [line] = logged_questions(caplog)
    assert "resultado=answered " in line
    assert line.endswith("trechos=0")
    assert message not in caplog.text
    assert reply not in caplog.text


def test_greeting_with_a_question_follows_the_normal_flow(make_app: MakeApp) -> None:
    embeddings = FakeEmbeddings()
    message = "oi, qual o prazo de troca?"

    response = ask(
        make_app,
        FakeChatModel(ChatScript(ANSWER)),
        body={"message": message},
        embeddings=embeddings,
    )

    assert read_events(response) == [*DELTAS, ANSWERED]
    assert embeddings.texts == [message]


@pytest.mark.parametrize(
    ("body", "status", "code"),
    [
        ({"message": "obrigada!"}, 503, "not_ready"),
        ({"message": "oi " * 400}, 400, "message_too_long"),
        (
            {"message": "oi", "history": [{"role": "system", "content": "x"}]},
            400,
            "invalid_request",
        ),
    ],
)
def test_small_talk_goes_through_the_same_checks(
    client: TestClient, body: dict[str, Any], status: int, code: str
) -> None:
    """CHAT-06, CHAT-07 e CHAT-10."""
    assert_problem(client.post(URL, json=body), status, code)


def test_question_after_small_talk_keeps_only_the_subject(make_app: MakeApp) -> None:
    """A reescrita e a LLM veem a conversa sem a troca de cumprimento."""
    model = FakeChatModel(ChatScript(ANSWER))
    rewrite_model = FakeChatModel(ChatScript(("Como devolvo um presente?",)))

    ask(
        make_app,
        model,
        body={
            "message": "e se for presente?",
            "history": [SUBJECT, SUBJECT_ANSWER, THANKS, THANKS_ANSWER],
        },
        rewrite_model=rewrite_model,
    )

    for prompt in (rewrite_model.calls[0].messages, model.calls[0].messages):
        text = "\n".join(message.text for message in prompt)
        assert SUBJECT["content"] in text
        assert SUBJECT_ANSWER["content"] in text
        assert THANKS["content"] not in text
        assert CLOSING_REPLY not in text


def test_question_after_only_small_talk_is_searched_as_it_is(make_app: MakeApp) -> None:
    """Sem assunto anterior não há o que reescrever."""
    embeddings, rewrite_model = FakeEmbeddings(), FakeChatModel()
    history = [
        {"role": "user", "content": "oi"},
        {"role": "assistant", "content": GREETING_REPLY},
    ]

    response = ask(
        make_app,
        FakeChatModel(ChatScript(ANSWER)),
        body={"message": QUESTION, "history": history},
        embeddings=embeddings,
        rewrite_model=rewrite_model,
    )

    assert read_events(response) == [*DELTAS, ANSWERED]
    assert embeddings.texts == [QUESTION]
    assert rewrite_model.calls == []
