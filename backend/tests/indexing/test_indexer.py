import asyncio
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import httpx
import httpx2
import pytest
from fastapi.testclient import TestClient
from ollama import ResponseError

from support_api.common.readiness import ReadinessSnapshot
from support_api.context import AppContext
from support_api.indexing import indexer
from support_api.indexing.indexer import run_indexer
from support_api.knowledge.models import KnowledgeBase, KnowledgeChunk, to_document
from support_api.settings import Settings
from tests.conftest import MakeApp, MakeContext, make_settings
from tests.fakes import FakeEmbeddings, FakeModelCatalog, make_providers

CHUNKS = (
    KnowledgeChunk("troca#1", "troca", "Troca", "Prazo", "Troca - Prazo\nAté 30 dias."),
    KnowledgeChunk("troca#2", "troca", "Troca", "Frete", "Troca - Frete\nPrimeira grátis."),
    KnowledgeChunk("cupons#1", "cupons", "Cupons", "Uso", "Cupons - Uso\nUm por pedido."),
)
KNOWLEDGE = KnowledgeBase(chunks=CHUNKS)
READY = ReadinessSnapshot("ready")
RETRY = 0.02
LONG_WAIT = 300
UNAVAILABLE = ("not_ready", "ollama_unavailable", "ollama serve")
FAILED = ("not_ready", "indexing_failed", None)


@dataclass
class CountingCatalog(FakeModelCatalog):
    """Registra o instante de cada consulta e pode demorar para responder."""

    delay: float = 0
    calls: list[float] = field(default_factory=list)
    called: asyncio.Condition = field(default_factory=asyncio.Condition)

    async def list_models(self) -> list[str]:
        async with self.called:
            self.calls.append(asyncio.get_running_loop().time())
            self.called.notify_all()
        await asyncio.sleep(self.delay)
        return await super().list_models()


def fast_settings(**overrides: Any) -> Settings:
    """`model_copy` não valida: permite espera menor que o mínimo de 1 s."""
    return make_settings().model_copy(update={"ollama_retry_seconds": RETRY, **overrides})


async def wait_for_calls(catalog: CountingCatalog, count: int) -> None:
    async with asyncio.timeout(5), catalog.called:
        await catalog.called.wait_for(lambda: len(catalog.calls) >= count)


async def stop(task: asyncio.Task[None]) -> None:
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def finish(task: asyncio.Task[None]) -> None:
    await asyncio.wait_for(task, 5)


def state(context: AppContext) -> tuple[str, str | None, str | None]:
    current = context.readiness.current
    return current.status, current.reason, current.command


def warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [item.getMessage() for item in caplog.records if item.levelno >= logging.WARNING]


async def test_indexes_every_chunk_and_marks_ready(make_context: MakeContext) -> None:
    vectors = {chunk.text: [float(index), 1.0] for index, chunk in enumerate(CHUNKS)}
    embeddings = FakeEmbeddings(vectors=vectors)
    context = make_context(knowledge=KNOWLEDGE, providers=make_providers(embeddings=embeddings))

    await finish(asyncio.create_task(run_indexer(context)))

    assert context.readiness.current == READY
    ids = [chunk.id for chunk in CHUNKS]
    assert context.vector_store.get_by_ids(ids) == [to_document(chunk) for chunk in CHUNKS]
    stored = context.vector_store.store
    assert {key: item["vector"] for key, item in stored.items()} == {
        chunk.id: vectors[chunk.text] for chunk in CHUNKS
    }


@pytest.mark.parametrize(
    ("chat_model", "embedding_model", "installed", "command", "missing"),
    [
        ("gemma4:12b", "bge-m3", ["bge-m3:latest"], "ollama pull gemma4:12b", ["gemma4:12b"]),
        ("gemma4:12b", "bge-m3", ["gemma4:12b"], "ollama pull bge-m3", ["bge-m3"]),
        (
            "gemma4:12b",
            "bge-m3",
            [],
            "ollama pull gemma4:12b && ollama pull bge-m3",
            ["gemma4:12b", "bge-m3"],
        ),
        # Sem tag vale só `:latest`; outra tag do mesmo modelo não serve.
        ("gemma4", "bge-m3", ["gemma4:12b", "bge-m3:latest"], "ollama pull gemma4", ["gemma4"]),
    ],
)
async def test_missing_model_shows_pull_command_and_skips_embedding(
    make_context: MakeContext,
    chat_model: str,
    embedding_model: str,
    installed: list[str],
    command: str,
    missing: list[str],
) -> None:
    embeddings = FakeEmbeddings()
    catalog = CountingCatalog(models=installed)
    settings = fast_settings(ollama_chat_model=chat_model, ollama_embedding_model=embedding_model)
    providers = make_providers(embeddings=embeddings, model_catalog=catalog)
    context = make_context(settings=settings, knowledge=KNOWLEDGE, providers=providers)

    task = asyncio.create_task(run_indexer(context))
    await wait_for_calls(catalog, 2)

    assert state(context) == ("not_ready", "model_missing", command)
    message = context.readiness.current.message or ""
    assert all(name in message for name in missing)
    assert embeddings.texts == []

    catalog.models = [f"{name}:latest" if ":" not in name else name for name in missing + installed]
    await finish(task)
    assert context.readiness.current == READY


@pytest.mark.parametrize("name", ["bge-m3", "bge-m3:latest", "localhost:5000/equipe/bge-m3"])
async def test_model_without_tag_matches_latest(make_context: MakeContext, name: str) -> None:
    installed = ["gemma4:12b", name if name.endswith(":latest") else f"{name}:latest"]
    context = make_context(
        settings=fast_settings(ollama_embedding_model=name),
        providers=make_providers(model_catalog=FakeModelCatalog(models=installed)),
    )

    await finish(asyncio.create_task(run_indexer(context)))

    assert context.readiness.current == READY


@pytest.mark.parametrize("error", [ConnectionError("fora"), httpx.ReadTimeout("lento")])
async def test_ollama_down_is_retried_after_interval_until_ready(
    make_context: MakeContext, error: Exception
) -> None:
    catalog = CountingCatalog(error=error)
    context = make_context(
        settings=fast_settings(ollama_retry_seconds=0.1),
        knowledge=KNOWLEDGE,
        providers=make_providers(model_catalog=catalog),
    )

    task = asyncio.create_task(run_indexer(context))
    await wait_for_calls(catalog, 2)

    assert state(context) == UNAVAILABLE
    assert context.readiness.current.message
    assert catalog.calls[1] - catalog.calls[0] >= 0.09

    catalog.error = None
    await finish(task)
    assert context.readiness.current == READY


async def test_ollama_that_accepts_but_never_answers_is_unavailable(
    make_context: MakeContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(indexer, "_CATALOG_TIMEOUT_SECONDS", 0.01)
    catalog = CountingCatalog(delay=LONG_WAIT)
    context = make_context(
        settings=fast_settings(), providers=make_providers(model_catalog=catalog)
    )

    task = asyncio.create_task(run_indexer(context))
    await wait_for_calls(catalog, 2)

    assert state(context) == UNAVAILABLE
    await stop(task)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (ConnectionError("caiu"), UNAVAILABLE),
        (httpx.ReadError("caiu"), UNAVAILABLE),
        (ResponseError("falha do modelo", 500), FAILED),
        (RuntimeError("não previsto"), FAILED),
    ],
)
async def test_embedding_failure_recovers_without_duplicates(
    make_context: MakeContext, error: Exception, expected: tuple[str, str, str | None]
) -> None:
    embeddings = FakeEmbeddings(error=error)
    catalog = CountingCatalog()
    context = make_context(
        settings=fast_settings(),
        knowledge=KNOWLEDGE,
        providers=make_providers(embeddings=embeddings, model_catalog=catalog),
    )
    # Trecho já gravado, como se a falha viesse depois de uma gravação parcial.
    context.vector_store.store[CHUNKS[0].id] = {
        "id": CHUNKS[0].id,
        "vector": [0.0, 1.0],
        "text": "antigo",
        "metadata": {},
    }

    task = asyncio.create_task(run_indexer(context))
    await wait_for_calls(catalog, 2)
    assert state(context) == expected
    assert context.readiness.current.message

    embeddings.error = None
    await finish(task)

    assert context.readiness.current == READY
    stored = context.vector_store.store
    assert {key: item["text"] for key, item in stored.items()} == {
        chunk.id: chunk.text for chunk in CHUNKS
    }


async def test_embedding_timeout_keeps_not_ready_then_recovers(make_context: MakeContext) -> None:
    embeddings = FakeEmbeddings(delay=LONG_WAIT)
    catalog = CountingCatalog()
    context = make_context(
        settings=fast_settings(ollama_embedding_timeout_seconds=0.05),
        knowledge=KNOWLEDGE,
        providers=make_providers(embeddings=embeddings, model_catalog=catalog),
    )

    task = asyncio.create_task(run_indexer(context))
    await wait_for_calls(catalog, 2)
    assert state(context) == FAILED
    assert "tempo" in (context.readiness.current.message or "")
    assert context.vector_store.store == {}

    embeddings.delay = 0
    await finish(task)
    assert context.readiness.current == READY


async def test_repeated_failure_is_logged_once_and_new_failure_is_logged(
    make_context: MakeContext, caplog: pytest.LogCaptureFixture
) -> None:
    catalog = CountingCatalog(error=ConnectionError("fora"))
    context = make_context(
        settings=fast_settings(), providers=make_providers(model_catalog=catalog)
    )

    task = asyncio.create_task(run_indexer(context))
    await wait_for_calls(catalog, 4)
    assert len(warnings(caplog)) == 1

    catalog.error = None
    catalog.models = ["gemma4:12b"]
    await wait_for_calls(catalog, len(catalog.calls) + 4)
    assert len(warnings(caplog)) == 2
    assert "bge-m3" in warnings(caplog)[1]

    # Duas falhas não previstas de tipos diferentes têm a mesma mensagem, mas não são a mesma falha.
    for count, error in enumerate((RuntimeError("a"), ValueError("b")), start=3):
        catalog.error = error
        await wait_for_calls(catalog, len(catalog.calls) + 4)
        assert len(warnings(caplog)) == count
    await stop(task)


@pytest.mark.parametrize(
    ("error", "unexpected"), [(ConnectionError("fora"), False), (RuntimeError("defeito"), True)]
)
async def test_only_unexpected_failure_is_logged_with_traceback(
    make_context: MakeContext, caplog: pytest.LogCaptureFixture, error: Exception, unexpected: bool
) -> None:
    catalog = CountingCatalog(error=error)
    context = make_context(
        settings=fast_settings(), providers=make_providers(model_catalog=catalog)
    )

    task = asyncio.create_task(run_indexer(context))
    await wait_for_calls(catalog, 2)
    await stop(task)

    [record] = [item for item in caplog.records if item.levelno >= logging.WARNING]
    logged = record.exc_info[1] if record.exc_info else None
    assert logged is (error if unexpected else None)


@pytest.mark.parametrize("phase", ["retry", "embedding"])
async def test_shutdown_leaves_no_error_and_no_pending_task(
    make_app: MakeApp, caplog: pytest.LogCaptureFixture, phase: str
) -> None:
    embeddings = FakeEmbeddings(delay=LONG_WAIT)
    catalog = CountingCatalog(error=RuntimeError("falha") if phase == "retry" else None)
    app = make_app(
        settings=make_settings(ollama_retry_seconds=LONG_WAIT),
        providers=make_providers(embeddings=embeddings, model_catalog=catalog),
        indexer=index_test_knowledge,
    )

    async with asyncio.timeout(5):
        async with app.router.lifespan_context(app):
            await wait_for_calls(catalog, 1)
            await asyncio.sleep(0.05)
            # Confere que o encerramento pega mesmo a fase pedida.
            assert bool(embeddings.texts) == (phase == "embedding")
            assert app.state.context.readiness.current.reason == (
                "indexing_failed" if phase == "retry" else "starting"
            )
            caplog.clear()

    assert asyncio.all_tasks() == {asyncio.current_task()}
    assert warnings(caplog) == []


async def index_test_knowledge(context: AppContext) -> None:
    context.knowledge = KNOWLEDGE
    await run_indexer(context)


def poll_ready(client: TestClient, until: Callable[[httpx2.Response], bool]) -> httpx2.Response:
    deadline = time.monotonic() + 5
    response = client.get("/health/ready")
    while not until(response) and time.monotonic() < deadline:
        time.sleep(0.01)
        response = client.get("/health/ready")
    return response


def test_health_ready_goes_from_503_to_200(make_app: MakeApp) -> None:
    catalog = FakeModelCatalog(models=["gemma4:12b"])
    app = make_app(
        settings=fast_settings(),
        providers=make_providers(model_catalog=catalog),
        indexer=index_test_knowledge,
    )
    with TestClient(app) as client:
        response = poll_ready(client, lambda response: response.json()["reason"] != "starting")
        assert response.status_code == 503
        assert response.json() == {
            "status": "not_ready",
            "reason": "model_missing",
            "message": "O modelo bge-m3 não está instalado.",
            "command": "ollama pull bge-m3",
        }

        catalog.models = ["gemma4:12b", "bge-m3:latest"]
        response = poll_ready(client, lambda response: response.status_code == 200)

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "reason": None, "message": None, "command": None}
