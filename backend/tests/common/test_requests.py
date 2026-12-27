"""Cancelamento do trabalho feito antes da resposta, quando o cliente sai."""

import asyncio

import pytest
from fastapi import Request
from starlette.types import Message

from support_api.common.requests import ClientDisconnectedError, cancel_on_disconnect


def request_with(*types: str) -> Request:
    """Requisição que entrega estas mensagens e depois não recebe mais nada."""
    messages = [{"type": kind} for kind in types]

    async def receive() -> Message:
        if not messages:
            await asyncio.Event().wait()
        return messages.pop(0)

    return Request({"type": "http"}, receive)


async def test_only_the_disconnect_message_cancels_the_work() -> None:
    async def work() -> str:
        await asyncio.sleep(0.01)
        return "pronto"

    assert await cancel_on_disconnect(request_with("http.request"), work()) == "pronto"


async def test_work_that_finished_with_the_disconnect_is_kept() -> None:
    async def work() -> str:
        return "pronto"

    assert await cancel_on_disconnect(request_with("http.disconnect"), work()) == "pronto"


async def test_waits_for_the_cancelled_work_to_finish() -> None:
    finished = False

    async def work() -> None:
        nonlocal finished
        try:
            await asyncio.sleep(60)
        finally:
            await asyncio.sleep(0.01)
            finished = True

    with pytest.raises(ClientDisconnectedError):
        await cancel_on_disconnect(request_with("http.disconnect"), work())

    assert finished
