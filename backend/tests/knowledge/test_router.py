from pathlib import Path

from fastapi.testclient import TestClient

from support_api.knowledge.loader import DOCUMENT_ORDER
from tests.conftest import MakeApp, make_settings

DOCUMENT = """---
id: {id}
titulo: Título de {id}
categoria: Categoria de {id}
---

> Conteúdo fictício, criado para demonstração.

## Perguntas frequentes

### Primeira?

Resposta um.

### Segunda?

Resposta dois.
"""


def faq_item(document_id: str, number: int, question: str, answer: str) -> dict[str, object]:
    return {
        "id": f"{document_id}-{number}",
        "category": f"Categoria de {document_id}",
        "question": question,
        "answer": answer,
        "source": {"documentId": document_id, "title": f"Título de {document_id}"},
    }


def test_faq_follows_contract_and_order_while_not_ready(make_app: MakeApp, tmp_path: Path) -> None:
    for name in ("canais-horarios", "devolucao"):
        (tmp_path / f"{name}.md").write_text(DOCUMENT.format(id=name), encoding="utf-8")

    app = make_app(settings=make_settings(rag_knowledge_base_path=tmp_path))
    with TestClient(app) as client:
        assert client.get("/health/ready").status_code == 503
        response = client.get("/api/faq")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {
        "items": [
            faq_item("devolucao", 1, "Primeira?", "Resposta um."),
            faq_item("devolucao", 2, "Segunda?", "Resposta dois."),
            faq_item("canais-horarios", 1, "Primeira?", "Resposta um."),
            faq_item("canais-horarios", 2, "Segunda?", "Resposta dois."),
        ]
    }


def test_faq_serves_every_question_of_the_real_documents(client: TestClient) -> None:
    items = client.get("/api/faq").json()["items"]

    folder = make_settings().rag_knowledge_base_path
    expected = [
        (name, line.removeprefix("### "))
        for name in DOCUMENT_ORDER
        for line in (folder / f"{name}.md").read_text(encoding="utf-8").splitlines()
        if line.startswith("### ")
    ]
    assert [(item["source"]["documentId"], item["question"]) for item in items] == expected
