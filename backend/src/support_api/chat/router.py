"""Rota POST /api/chat."""

from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import aclosing, suppress
from typing import Annotated

from anyio import BrokenResourceError
from fastapi import APIRouter, Depends
from fastapi.sse import EventSourceResponse, ServerSentEvent

from support_api.chat.service import stream_answer
from support_api.common.requests import ChatRequest, ready_chat_request
from support_api.context import AppContext, get_context
from support_api.retrieval.retriever import search

router = APIRouter()


async def open_answer(
    request: Annotated[ChatRequest, Depends(ready_chat_request)],
    context: Annotated[AppContext, Depends(get_context)],
) -> AsyncIterator[AsyncGenerator[ServerSentEvent]]:
    """Busca antes do SSE, para uma falha ainda virar 503, e fecha a resposta no fim.

    O FastAPI não fecha o gerador da rota quando o cliente desconecta: sem isto, a chamada à LLM só
    pararia quando o coletor de lixo passasse. A saída desta dependência roda depois do envio.
    """
    chunks = await search(context, request.message, context.settings.rag_min_score)
    async with aclosing(stream_answer(context, request, chunks)) as events:
        # O FastAPI fecha seu canal interno antes de parar de escrever nele. Acontece só quando o
        # cliente desconecta com texto na fila, e apareceria no log como erro da aplicação.
        with suppress(BrokenResourceError):
            yield events


@router.post("/api/chat", response_class=EventSourceResponse)
async def chat(
    events: Annotated[AsyncGenerator[ServerSentEvent], Depends(open_answer)],
) -> AsyncIterator[ServerSentEvent]:
    async for event in events:
        yield event
