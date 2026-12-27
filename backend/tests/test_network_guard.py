import asyncio
import socket

import pytest


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "::1"])
async def test_connecting_to_ollama_port_fails_the_test(host: str) -> None:
    with pytest.raises(pytest.fail.Exception):
        await asyncio.open_connection(host, 11434)


def test_resolving_external_name_fails_the_test() -> None:
    with pytest.raises(pytest.fail.Exception):
        socket.create_connection(("example.com", 443))


@pytest.mark.parametrize("method", ["connect", "connect_ex"])
def test_connecting_to_external_address_fails_the_test(method: str) -> None:
    with socket.socket() as sock, pytest.raises(pytest.fail.Exception):
        getattr(sock, method)(("192.0.2.1", 443))
