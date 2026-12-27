from fastapi.testclient import TestClient

from tests.conftest import MakeApp

COMMAND = "ollama pull bge-m3"


def test_live_is_200_while_not_ready(client: TestClient) -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "live"}


def test_ready_is_503_starting_before_indexing(client: TestClient) -> None:
    response = client.get("/health/ready")

    assert response.status_code == 503
    body = response.json()
    assert body.keys() == {"status", "reason", "message", "command"}
    assert (body["status"], body["reason"], body["command"]) == ("not_ready", "starting", None)
    assert body["message"]


def test_ready_shows_reason_message_and_command(make_app: MakeApp) -> None:
    app = make_app()
    with TestClient(app) as client:
        app.state.context.readiness.mark_not_ready("model_missing", "Falta o modelo.", COMMAND)
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "reason": "model_missing",
        "message": "Falta o modelo.",
        "command": COMMAND,
    }


def test_ready_is_200_after_indexing(make_app: MakeApp) -> None:
    with TestClient(make_app(ready=True)) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "reason": None, "message": None, "command": None}
