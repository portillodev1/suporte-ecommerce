"""Geração da resposta em eventos SSE."""

import asyncio
import logging
import time
from collections.abc import AsyncGenerator, Iterator, Sequence
from contextlib import aclosing, contextmanager
from dataclasses import dataclass
from typing import Literal, cast

from fastapi.sse import ServerSentEvent
from langchain_core.messages import AIMessageChunk, BaseMessage

from support_api.chat.history import trim_history
from support_api.chat.prompt import REFUSAL, build_messages, is_refusal
from support_api.common.requests import ChatRequest
from support_api.context import AppContext
from support_api.retrieval.retriever import RetrievedChunk

logger = logging.getLogger(__name__)

_ERROR_MESSAGES = {
    "llm_failed": "Não foi possível concluir a resposta. Tente de novo.",
    "llm_timeout": "A resposta demorou demais. Tente de novo.",
}


class IncompleteAnswerError(Exception):
    """O modelo parou sem avisar que terminou, ou terminou sem texto."""


@dataclass(slots=True)
class QuestionRecord:
    # Só muda quando a pergunta termina: o cancelamento pode interromper em qualquer ponto.
    outcome: str = "cancelled"
    chunks: int = 0


@contextmanager
def log_question() -> Iterator[QuestionRecord]:
    """Registra uma única linha ao sair, com a duração desde a entrada e sem nada da conversa."""
    started = time.perf_counter()
    record = QuestionRecord()
    try:
        yield record
    finally:
        logger.info(
            "Pergunta encerrada: resultado=%s duracao=%.1fs trechos=%d",
            record.outcome,
            time.perf_counter() - started,
            record.chunks,
        )


async def stream_small_talk(reply: str, record: QuestionRecord) -> AsyncGenerator[ServerSentEvent]:
    """Transmite a resposta fixa a um cumprimento, agradecimento ou despedida."""
    yield _delta(reply)
    record.outcome = "answered"
    yield _done("answered", ())


async def stream_answer(
    context: AppContext,
    request: ChatRequest,
    chunks: Sequence[RetrievedChunk],
    record: QuestionRecord,
) -> AsyncGenerator[ServerSentEvent]:
    """Transmite a resposta e termina com exatamente um `done` ou `error`, salvo cancelamento."""
    if not chunks:
        yield _delta(REFUSAL)
        record.outcome = "no_context"
        yield _done("no_context", ())
        return

    history = trim_history(request.history, context.settings)
    messages = build_messages(request.message, history, chunks)
    answer = ""
    try:
        async with aclosing(_generate(context, messages)) as texts:
            async for text in texts:
                answer += text
                yield _delta(text)
        if not answer.strip():
            raise IncompleteAnswerError
    except TimeoutError:
        record.outcome = "llm_timeout"
        yield _error("llm_timeout")
    except Exception as error:
        # Cada provedor falha com exceções próprias. O log leva só o tipo, nunca a conversa.
        logger.warning("A LLM falhou: %s", type(error).__name__)
        record.outcome = "llm_failed"
        yield _error("llm_failed")
    else:
        if is_refusal(answer):
            record.outcome = "no_context"
            yield _done("no_context", ())
        else:
            record.outcome = "answered"
            yield _done("answered", chunks)


async def _generate(context: AppContext, messages: list[BaseMessage]) -> AsyncGenerator[str]:
    """Textos da LLM, sob um prazo único para a resposta inteira."""
    deadline = asyncio.get_running_loop().time() + context.settings.ollama_chat_timeout_seconds
    finished = False
    # O LangChain anota AsyncIterator, mas devolve um gerador, que o aclosing exige.
    stream = cast(AsyncGenerator[AIMessageChunk], context.chat_model.astream(messages))
    async with aclosing(stream):
        while True:
            # Sem `yield` dentro do prazo: ele estouraria fora deste gerador.
            async with asyncio.timeout_at(deadline):
                chunk = await anext(stream, None)
            if chunk is None:
                break
            # Um stream cortado também acaba sem exceção: só `done` prova que o modelo terminou.
            finished = finished or chunk.response_metadata.get("done") is True
            if chunk.text:
                yield chunk.text
    if not finished:
        raise IncompleteAnswerError


def _delta(text: str) -> ServerSentEvent:
    return ServerSentEvent(event="delta", data={"text": text})


def _done(
    outcome: Literal["answered", "no_context"], chunks: Sequence[RetrievedChunk]
) -> ServerSentEvent:
    # Os trechos já vêm da maior nota para a menor, e o dict mantém a primeira posição.
    titles = {item.chunk.document_id: item.chunk.title for item in chunks}
    sources = [{"documentId": key, "title": title} for key, title in titles.items()]
    return ServerSentEvent(event="done", data={"outcome": outcome, "sources": sources})


def _error(code: Literal["llm_failed", "llm_timeout"]) -> ServerSentEvent:
    return ServerSentEvent(event="error", data={"code": code, "message": _ERROR_MESSAGES[code]})
