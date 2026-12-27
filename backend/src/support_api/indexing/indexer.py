"""Indexação em segundo plano. Implementada na T4."""

import asyncio

from support_api.context import AppContext


async def run_indexer(context: AppContext) -> None:
    await asyncio.Event().wait()
