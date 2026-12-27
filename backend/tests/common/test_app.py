import asyncio
import logging

import pytest

from support_api.context import AppContext
from tests.conftest import MakeApp


async def test_shutdown_cancels_the_indexer_and_waits_for_it(
    make_app: MakeApp, caplog: pytest.LogCaptureFixture
) -> None:
    events: list[str] = []

    async def indexer(context: AppContext) -> None:
        events.append("started")
        try:
            await asyncio.Event().wait()
        finally:
            await asyncio.sleep(0)
            events.append("finished")

    app = make_app(indexer=indexer)
    async with app.router.lifespan_context(app):
        await asyncio.sleep(0)
        assert events == ["started"]

    assert events == ["started", "finished"]
    await asyncio.sleep(0)
    assert caplog.records == []


async def test_unexpected_indexer_error_is_logged(
    make_app: MakeApp, caplog: pytest.LogCaptureFixture
) -> None:
    error = RuntimeError("boom")

    async def indexer(context: AppContext) -> None:
        raise error

    app = make_app(indexer=indexer)
    async with app.router.lifespan_context(app):
        await asyncio.sleep(0.01)
        # O registro sai na hora da falha, não só no encerramento.
        [record] = caplog.records

    assert (record.name, record.levelno) == ("support_api.app", logging.ERROR)
    assert record.exc_info
    assert record.exc_info[1] is error
