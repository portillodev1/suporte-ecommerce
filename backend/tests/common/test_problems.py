"""Erros HTTP em uma rota que existe só no teste, com o corpo de /api/chat."""

from collections.abc import Iterator
from typing import Annotated, Any

import httpx2
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from support_api.common.requests import ChatRequest, ready_chat_request
from tests.conftest import MakeApp, make_settings

JSON = {"content-type": "application/json"}
MAX_BYTES = 1024
MAX_LENGTH = 20


def make_client(make_app: MakeApp, *, ready: bool) -> TestClient:
    settings = make_settings(chat_max_request_bytes=MAX_BYTES, chat_max_message_length=MAX_LENGTH)
    app = make_app(settings=settings, ready=ready)

    @app.post("/test/echo")
    async def echo(request: Annotated[ChatRequest, Depends(ready_chat_request)]) -> dict[str, Any]:
        return {"message": request.message, "history": [m.model_dump() for m in request.history]}

    @app.get("/test/boom")
    async def boom() -> None:
        raise RuntimeError("segredo interno")

    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def ready_client(make_app: MakeApp) -> Iterator[TestClient]:
    with make_client(make_app, ready=True) as client:
        yield client


def assert_problem(response: httpx2.Response, status: int, code: str) -> dict[str, Any]:
    body: dict[str, Any] = response.json()
    assert (response.status_code, body["status"], body["code"]) == (status, status, code)
    assert response.headers["content-type"] == "application/problem+json"
    assert body["type"] == "about:blank"
    assert body["title"]
    assert body["detail"]
    return body


def test_valid_request_is_trimmed_and_keeps_history(ready_client: TestClient) -> None:
    history = [{"role": "user", "content": "Oi"}, {"role": "assistant", "content": "Olá!"}]

    response = ready_client.post("/test/echo", json={"message": "  troca  ", "history": history})

    assert response.json() == {"message": "troca", "history": history}


@pytest.mark.parametrize("body", [{"message": "Oi"}, {"message": "Oi", "history": None}])
def test_missing_or_null_history_is_empty(ready_client: TestClient, body: dict[str, Any]) -> None:
    assert ready_client.post("/test/echo", json=body).json() == {"message": "Oi", "history": []}


@pytest.mark.parametrize("body", [{}, {"message": None}, {"message": ""}, {"message": " \n\t "}])
def test_empty_message_is_message_required(ready_client: TestClient, body: dict[str, Any]) -> None:
    assert_problem(ready_client.post("/test/echo", json=body), 400, "message_required")


def test_message_length_limit_counts_trimmed_characters(ready_client: TestClient) -> None:
    at_limit = ready_client.post("/test/echo", json={"message": f" {'ã' * MAX_LENGTH} "})
    above = ready_client.post("/test/echo", json={"message": "ã" * (MAX_LENGTH + 1)})

    assert at_limit.status_code == 200
    body = assert_problem(above, 400, "message_too_long")
    assert body["title"] == "Mensagem muito longa"
    assert body["detail"] == f"A mensagem pode ter no máximo {MAX_LENGTH} caracteres."


@pytest.mark.parametrize(
    ("content", "headers"),
    [
        (b'{"message": "segredo"', JSON),
        (b'{"message": "\xff"}', JSON),
        (b"", JSON),
        (b"null", JSON),
        (b'{"message": "segredo \\ud800"}', JSON),
        (b'{"message": "Oi", "history": [{"role": "user", "content": "segredo \\ud800"}]}', JSON),
        (b'{"message": 1}', JSON),
        (b'{"message": "segredo"}', {"content-type": "text/plain"}),
        (b'{"message": "segredo"}', {}),
        (b'{"message": "Oi", "history": [{"role": "system", "content": "segredo"}]}', JSON),
        (b'{"message": "Oi", "history": [{"role": "User", "content": "segredo"}]}', JSON),
        (b'{"message": "Oi", "history": [{"role": "user", "content": ""}]}', JSON),
        (b'{"message": "Oi", "history": [{"role": "user"}]}', JSON),
    ],
)
def test_malformed_request_is_invalid_request(
    ready_client: TestClient, content: bytes, headers: dict[str, str]
) -> None:
    response = ready_client.post("/test/echo", content=content, headers=headers)

    assert_problem(response, 400, "invalid_request")
    assert "segredo" not in response.text


def body_of_size(size: int) -> bytes:
    return b'{"message": "Oi"}'.ljust(size)


def chunks(content: bytes) -> Iterator[bytes]:
    for start in range(0, len(content), 100):
        yield content[start : start + 100]


@pytest.mark.parametrize("chunked", [False, True])
def test_body_above_limit_is_payload_too_large(ready_client: TestClient, chunked: bool) -> None:
    def post(size: int) -> httpx2.Response:
        body = body_of_size(size)
        return ready_client.post(
            "/test/echo", content=chunks(body) if chunked else body, headers=JSON
        )

    assert post(MAX_BYTES).status_code == 200
    assert_problem(post(MAX_BYTES + 1), 413, "payload_too_large")


def test_not_ready_is_503_with_reason_and_retry_after(make_app: MakeApp) -> None:
    with make_client(make_app, ready=False) as client:
        response = client.post("/test/echo", json={"message": "Oi"})

    assert assert_problem(response, 503, "not_ready")["reason"] == "starting"
    assert response.headers["retry-after"] == "10"


@pytest.mark.parametrize(
    ("content", "status"),
    [(b"{", 400), (b'{"message": ""}', 400), (body_of_size(MAX_BYTES + 1), 413)],
)
def test_body_errors_come_before_readiness(make_app: MakeApp, content: bytes, status: int) -> None:
    with make_client(make_app, ready=False) as client:
        assert client.post("/test/echo", content=content, headers=JSON).status_code == status


def test_unexpected_error_hides_internal_detail(ready_client: TestClient) -> None:
    response = ready_client.get("/test/boom")

    assert_problem(response, 500, "internal_error")
    assert "segredo" not in response.text


def test_unknown_route_is_404(ready_client: TestClient) -> None:
    assert ready_client.get("/api/desconhecida").status_code == 404
