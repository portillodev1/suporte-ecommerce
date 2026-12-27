"""Rota POST /api/chat."""

from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import aclosing, suppress
from typing import Annotated

from anyio import BrokenResourceError
from fastapi import APIRouter, Depends, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent

from support_api.chat.service import log_question, stream_answer, stream_small_talk
from support_api.chat.small_talk import small_talk_reply
from support_api.common.problems import ProblemError
from support_api.common.requests import (
    ChatRequest,
    ClientDisconnectedError,
    cancel_on_disconnect,
    ready_chat_request,
)
from support_api.context import AppContext, get_context
from support_api.retrieval.retriever import RetrievedChunk, search
from support_api.retrieval.rewriter import rewrite_question

router = APIRouter()


async def open_answer(
    http_request: Request,
    request: Annotated[ChatRequest, Depends(ready_chat_request)],
    context: Annotated[AppContext, Depends(get_context)],
) -> AsyncIterator[AsyncGenerator[ServerSentEvent]]:
    """Busca antes do SSE, para uma falha ainda virar 503, e fecha a resposta no fim.

    O FastAPI não fecha o gerador da rota quando o cliente desconecta: sem isto, a chamada à LLM só
    pararia quando o coletor de lixo passasse. A saída desta dependência roda depois do envio.
    """
    with log_question() as record:
        reply = small_talk_reply(request.message)
        if reply:
            answer = stream_small_talk(reply, record)
        else:
            try:
                chunks = await cancel_on_disconnect(http_request, _find_chunks(context, request))
            except ClientDisconnectedError:
                raise
            except Exception as error:
                record.outcome = error.code if isinstance(error, ProblemError) else "internal_error"
                raise
            record.chunks = len(chunks)
            answer = stream_answer(context, request, chunks, record)
        async with aclosing(answer) as events:
            # O FastAPI fecha seu canal interno antes de parar de escrever nele. Acontece só quando
            # o cliente desconecta com texto na fila, e apareceria no log como erro da aplicação.
            with suppress(BrokenResourceError):
                yield events


async def _find_chunks(context: AppContext, request: ChatRequest) -> list[RetrievedChunk]:
    # Só a busca usa a reescrita: a LLM recebe a pergunta original e o histórico.
    query = await rewrite_question(context, request.message, request.history)
    return await search(context, query, context.settings.rag_min_score)


@router.post("/api/chat", response_class=EventSourceResponse)
async def chat(
    events: Annotated[AsyncGenerator[ServerSentEvent], Depends(open_answer)],
) -> AsyncIterator[ServerSentEvent]:
    async for event in events:
        yield event
