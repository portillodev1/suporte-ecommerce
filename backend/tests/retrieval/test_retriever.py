"""Busca: quantidade, ordem, nota mínima e falha do embedding (RET-01, RET-02 e CHAT-12)."""

import asyncio

import httpx
import ollama
import pytest

from support_api.context import AppContext
from support_api.retrieval.retriever import RetrievalError, search
from tests.conftest import MakeContext, make_settings
from tests.fakes import FakeEmbeddings, make_providers
from tests.retrieval.samples import QUESTION, QUESTION_VECTOR, make_chunk, store_chunks


async def search_scores(context: AppContext, min_score: float | None) -> dict[str, float]:
    found = await search(context, QUESTION, min_score)
    return {item.chunk.document_id: item.score for item in found}


async def test_relevant_chunk_comes_back_complete_with_score(make_context: MakeContext) -> None:
    embeddings = FakeEmbeddings(vectors={QUESTION: QUESTION_VECTOR}, default=[0.0, 1.0])
    context = make_context(providers=make_providers(embeddings=embeddings))
    store_chunks(context, {"devolucao": 0.8, "frete": 0.1})

    [found] = await search(context, QUESTION, 0.45)

    assert found.chunk == make_chunk("devolucao")
    assert found.score == pytest.approx(0.8)
    assert embeddings.texts == [QUESTION]


async def test_out_of_scope_question_finds_nothing(make_context: MakeContext) -> None:
    context = make_context()
    store_chunks(context, {"devolucao": 0.38, "frete": 0.24})

    assert await search(context, QUESTION, 0.45) == []


async def test_empty_store_finds_nothing(make_context: MakeContext) -> None:
    assert await search(make_context(), QUESTION, None) == []


async def test_score_equal_to_minimum_is_kept(make_context: MakeContext) -> None:
    context = make_context()
    store_chunks(context, {"limite": 0.6, "abaixo": 0.59})
    exact = (await search_scores(context, None))["limite"]

    assert await search_scores(context, exact) == {"limite": exact}


@pytest.mark.parametrize("min_score", [None, 0.45])
async def test_more_candidates_than_limit_keeps_the_best_in_order(
    make_context: MakeContext, min_score: float | None
) -> None:
    context = make_context()
    store_chunks(context, {"c": 0.7, "f": 0.5, "a": 0.9, "e": 0.55, "b": 0.8, "d": 0.6})

    scores = await search_scores(context, min_score)

    assert list(scores) == ["a", "b", "c", "d"]
    assert list(scores.values()) == pytest.approx([0.9, 0.8, 0.7, 0.6])


async def test_limit_comes_from_settings(make_context: MakeContext) -> None:
    context = make_context(settings=make_settings(rag_top_k=2))
    store_chunks(context, {"c": 0.7, "a": 0.9, "b": 0.8})

    assert list(await search_scores(context, None)) == ["a", "b"]


@pytest.mark.parametrize(
    "error",
    [
        ConnectionError("segredo"),
        httpx.ConnectError("segredo"),
        httpx.ReadTimeout("segredo"),
        ollama.ResponseError("segredo", 404),
    ],
    ids=lambda error: type(error).__name__,
)
async def test_embedding_failure_is_retrieval_error(
    make_context: MakeContext, caplog: pytest.LogCaptureFixture, error: Exception
) -> None:
    context = make_context(providers=make_providers(embeddings=FakeEmbeddings(error=error)))
    store_chunks(context, {"devolucao": 0.8})

    with pytest.raises(RetrievalError) as raised:
        await search(context, QUESTION, None)

    assert raised.value.__cause__ is error
    assert type(error).__name__ in caplog.text
    assert "segredo" not in caplog.text
    assert QUESTION not in caplog.text


async def test_slow_embedding_is_retrieval_error(make_context: MakeContext) -> None:
    settings = make_settings().model_copy(update={"ollama_embedding_timeout_seconds": 0.01})
    context = make_context(
        settings=settings, providers=make_providers(embeddings=FakeEmbeddings(delay=1))
    )

    with pytest.raises(RetrievalError) as raised:
        await search(context, QUESTION, None)

    assert isinstance(raised.value.__cause__, TimeoutError)


async def test_cancellation_is_not_a_retrieval_error(make_context: MakeContext) -> None:
    embeddings = FakeEmbeddings(delay=1)
    context = make_context(providers=make_providers(embeddings=embeddings))
    searching = asyncio.create_task(search(context, QUESTION, None))
    await asyncio.sleep(0.01)
    assert embeddings.texts == [QUESTION]

    searching.cancel()

    with pytest.raises(asyncio.CancelledError):
        await searching
