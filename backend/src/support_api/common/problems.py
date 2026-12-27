"""Erros HTTP em application/problem+json, sempre com a extensão `code`."""

from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class ProblemError(Exception):
    """Erro que vira resposta problem+json. Nunca incluir texto do cliente."""

    def __init__(
        self,
        status: int,
        code: str,
        title: str,
        detail: str,
        *,
        headers: Mapping[str, str] | None = None,
        extensions: Mapping[str, str | None] | None = None,
    ) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.title = title
        self.detail = detail
        self.headers = headers
        self.extensions = extensions or {}

    def to_response(self) -> JSONResponse:
        return JSONResponse(
            {
                "type": "about:blank",
                "title": self.title,
                "status": self.status,
                "detail": self.detail,
                "code": self.code,
                **self.extensions,
            },
            status_code=self.status,
            headers=self.headers,
            media_type="application/problem+json",
        )


def _invalid_request() -> ProblemError:
    return ProblemError(
        400, "invalid_request", "Requisição inválida", "O formato da requisição é inválido."
    )


def _payload_too_large() -> ProblemError:
    return ProblemError(
        413, "payload_too_large", "Requisição muito grande", "A requisição passa do tamanho máximo."
    )


class BodyLimitMiddleware:
    """Limita o corpo da requisição.

    O `max_body_size` do FastAPI não serve: com `Content-Length` acima do limite, ele troca a
    resposta por texto puro depois dos tratadores de erro.
    """

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_length = Headers(scope=scope).get("content-length", "")
        if content_length.isdecimal() and int(content_length) > self.max_bytes:
            await _payload_too_large().to_response()(scope, receive, send)
            return

        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    # O FastAPI só deixa passar HTTPException durante a leitura do corpo.
                    raise HTTPException(413)
            return message

        await self.app(scope, limited_receive, send)


def register_problem_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def handle_problem(_: Request, error: ProblemError) -> Response:
        return error.to_response()

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, __: RequestValidationError) -> Response:
        return _invalid_request().to_response()

    @app.exception_handler(HTTPException)
    async def handle_http(request: Request, error: HTTPException) -> Response:
        if error.status_code == 413:
            return _payload_too_large().to_response()
        if error.status_code == 400:  # O FastAPI usa 400 para corpo que não é UTF-8.
            return _invalid_request().to_response()
        return await http_exception_handler(request, error)

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, __: Exception) -> Response:
        return ProblemError(
            500, "internal_error", "Erro interno", "Ocorreu um erro inesperado. Tente de novo."
        ).to_response()
