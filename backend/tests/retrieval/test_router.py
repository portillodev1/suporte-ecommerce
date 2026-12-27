"""POST /api/dev/search: contrato, ambiente e erros (RET-03, RET-04, CHAT-12 e CONV-01 a 03)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from support_api.app import Indexer
from support_api.context import AppContext
from support_api.settings import Settings
from tests.conftest import MakeApp, make_settings
from tests.fakes import ChatScript, FakeChatModel, FakeEmbeddings, make_providers
from tests.retrieval.samples import QUESTION, store_chunks

URL = "/api/dev/search"


def indexer_with(scores: dict[str, float]) -> Indexer:
    async def indexer(context: AppContext) -> None:
        store_chunks(context, scores)
        context.readiness.mark_ready()

    return indexer


def assert_problem(response: Any, status: int, code: str) -> None:
    assert (response.status_code, response.json()["code"]) == (status, code)
    assert response.headers["content-type"] == "application/problem+json"


def test_response_follows_contract_without_minimum_score(make_app: MakeApp) -> None:
    app = make_app(
        settings=make_settings(rag_min_score=0.7),
        indexer=indexer_with({"frete": 0.2, "devolucao": 0.8}),
    )

    with TestClient(app) as client:
        response = client.post(URL, json={"message": f"  {QUESTION} "})

    def result(name: str, score: float) -> dict[str, Any]:
        return {
            "documentId": name,
            "title": f"Título de {name}",
            "section": "Prazo",
            "score": pytest.approx(score),
        }

    assert response.status_code == 200
    assert response.json() == {
        "query": QUESTION,
        "minScore": 0.7,
        "results": [result("devolucao", 0.8), result("frete", 0.2)],
    }


@pytest.mark.parametrize(
    ("script", "query"),
    [
        (ChatScript(("Como devolvo um presente?",)), "Como devolvo um presente?"),
        (ChatScript(("Como devolvo",), done=False), QUESTION),
    ],
    ids=["rewritten", "failed_rewrite"],
)
def test_query_is_the_text_used_in_the_search(
    make_app: MakeApp, script: ChatScript, query: str
) -> None:
    """CONV-01 e CONV-03."""
    embeddings = FakeEmbeddings()
    providers = make_providers(embeddings=embeddings, rewrite_model=FakeChatModel(script))
    app = make_app(providers=providers, indexer=indexer_with({"devolucao": 0.8}))
    history = [{"role": "user", "content": "Qual o prazo de devolução?"}]

    with TestClient(app) as client:
        response = client.post(URL, json={"message": QUESTION, "history": history})

    assert response.status_code == 200
    assert response.json()["query"] == query
    assert embeddings.texts == [query]
    assert [item["documentId"] for item in response.json()["results"]] == ["devolucao"]


def test_results_are_limited_to_top_k(make_app: MakeApp) -> None:
    scores = {"a": 0.9, "b": 0.8, "c": 0.7, "d": 0.3, "e": 0.2}

    with TestClient(make_app(indexer=indexer_with(scores))) as client:
        results = client.post(URL, json={"message": QUESTION}).json()["results"]

    assert [item["documentId"] for item in results] == ["a", "b", "c", "d"]


def test_route_does_not_exist_in_production(make_app: MakeApp) -> None:
    app = make_app(settings=make_settings(environment="production"), ready=True)

    with TestClient(app) as client:
        assert client.post(URL, json={"message": QUESTION}).status_code == 404


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({"message": " "}, "message_required"),
        ({"message": "a" * 1001}, "message_too_long"),
        ({"message": QUESTION, "history": [{"role": "system", "content": "x"}]}, "invalid_request"),
    ],
)
def test_invalid_body_is_400_even_when_not_ready(
    client: TestClient, body: dict[str, Any], code: str
) -> None:
    assert_problem(client.post(URL, json=body), 400, code)


def test_not_ready_is_503(client: TestClient) -> None:
    response = client.post(URL, json={"message": QUESTION})

    assert_problem(response, 503, "not_ready")
    assert response.json()["reason"] == "starting"


@pytest.mark.parametrize(
    ("embeddings", "settings"),
    [
        (FakeEmbeddings(error=ConnectionError("segredo")), make_settings()),
        (
            FakeEmbeddings(delay=1),
            make_settings().model_copy(update={"ollama_embedding_timeout_seconds": 0.01}),
        ),
    ],
    ids=["failure", "timeout"],
)
def test_embedding_problem_is_ollama_unavailable(
    make_app: MakeApp, embeddings: FakeEmbeddings, settings: Settings
) -> None:
    app = make_app(settings=settings, providers=make_providers(embeddings=embeddings), ready=True)

    with TestClient(app) as client:
        response = client.post(URL, json={"message": QUESTION})

    assert_problem(response, 503, "ollama_unavailable")
    assert "segredo" not in response.text
    assert QUESTION not in response.text
