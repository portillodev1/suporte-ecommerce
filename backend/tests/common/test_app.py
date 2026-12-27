import asyncio

from support_api.context import AppContext
from tests.conftest import MakeApp


async def test_shutdown_cancels_the_indexer_and_waits_for_it(make_app: MakeApp) -> None:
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
