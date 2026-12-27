"""Corpo e verificações comuns a /api/chat e /api/dev/search."""

import asyncio
import logging
from collections.abc import Coroutine
from dataclasses import dataclass
from typing import Annotated, Any, Literal

from fastapi import Depends, Request
from pydantic import BaseModel, StringConstraints

from support_api.common.problems import ProblemError
from support_api.context import AppContext, get_context

logger = logging.getLogger(__name__)


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChatRequestBody(BaseModel):
    # A restrição também faz o Pydantic recusar surrogate isolado, que quebraria no Ollama.
    message: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None
    history: list[HistoryMessage] | None = None


@dataclass(frozen=True, slots=True)
class ChatRequest:
    message: str
    history: tuple[HistoryMessage, ...]


def escape_markup(text: str) -> str:
    """Impede que o cliente abra ou feche as marcações usadas nos prompts."""
    return text.replace("<", "\N{SINGLE LEFT-POINTING ANGLE QUOTATION MARK}")


async def parse_chat_request(
    body: ChatRequestBody, context: Annotated[AppContext, Depends(get_context)]
) -> ChatRequest:
    message = (body.message or "").strip()
    if not message:
        raise ProblemError(400, "message_required", "Mensagem vazia", "Escreva uma mensagem.")
    max_length = context.settings.chat_max_message_length
    if len(message) > max_length:
        raise ProblemError(
            400,
            "message_too_long",
            "Mensagem muito longa",
            f"A mensagem pode ter no máximo {max_length} caracteres.",
        )
    return ChatRequest(message, tuple(body.history or ()))


async def require_ready(context: Annotated[AppContext, Depends(get_context)]) -> None:
    snapshot = context.readiness.current
    if snapshot.status != "ready":
        raise ProblemError(
            503,
            "not_ready",
            "Atendimento indisponível",
            "O atendimento ainda não está pronto. Tente de novo em instantes.",
            headers={"Retry-After": "10"},
            extensions={"reason": snapshot.reason},
        )


async def ready_chat_request(
    request: Annotated[ChatRequest, Depends(parse_chat_request)],
    context: Annotated[AppContext, Depends(get_context)],
) -> ChatRequest:
    """Valida o corpo (400) e só depois a prontidão (503).

    Com `require_ready` como dependência irmã, o FastAPI responderia 503 para um corpo inválido.
    """
    await require_ready(context)
    return request


class ClientDisconnectedError(ProblemError):
    """O cliente saiu antes da resposta. Ninguém recebe este erro: ele só encerra a rota."""

    def __init__(self) -> None:
        super().__init__(
            499, "client_disconnected", "Requisição cancelada", "O cliente cancelou a requisição."
        )


async def cancel_on_disconnect[T](request: Request, work: Coroutine[Any, Any, T]) -> T:
    """Roda `work` e o cancela se o cliente desconectar. O corpo já precisa ter sido lido.

    O FastAPI só percebe a desconexão depois que a resposta começa.
    """
    working = asyncio.create_task(work)
    leaving = asyncio.create_task(_wait_for_disconnect(request))
    try:
        await asyncio.wait((working, leaving), return_when=asyncio.FIRST_COMPLETED)
        if working.done():
            return working.result()
        logger.info("O cliente desconectou antes da resposta")
        raise ClientDisconnectedError
    finally:
        working.cancel()
        leaving.cancel()
        await asyncio.gather(working, leaving, return_exceptions=True)


async def _wait_for_disconnect(request: Request) -> None:
    while (await request.receive())["type"] != "http.disconnect":
        pass
