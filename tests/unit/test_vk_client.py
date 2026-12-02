import asyncio

import httpx
import pytest
from fastapi import HTTPException

from core.vk_client import fetch_profile


def test_vk_client_preserves_parameters_and_reads_profile():
    seen = []

    def handle(request):
        seen.append(request)
        if request.url.path == "/token":
            return httpx.Response(200, json={"access_token": "fake-token"})
        return httpx.Response(200, json={"response": [{"id": 7}]})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            return await fetch_profile(
                "https://vk.test/token?client_id=demo",
                "https://vk.test/user?v=5.1",
                "code",
                "https://app.test/callback",
                client=client,
            )

    assert asyncio.run(run()) == {"id": 7}
    assert seen[0].url.params["client_id"] == "demo"
    assert seen[0].url.params["code"] == "code"
    assert seen[1].url.params["access_token"] == "fake-token"
    assert seen[0].extensions["timeout"]["read"] == 10


@pytest.mark.parametrize("payload", [{"error": "failure"}, {"access_token": "fake"}])
def test_vk_errors_do_not_leak_tokens(payload):
    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(lambda r: httpx.Response(200, json=payload))
        ) as client:
            return await fetch_profile(
                "https://vk.test/token",
                "https://vk.test/user",
                "code",
                "https://app.test/callback",
                client=client,
            )

    with pytest.raises(HTTPException) as error:
        asyncio.run(run())
    assert error.value.status_code == 502
    assert "fake" not in error.value.detail


def test_timeout_is_reported_as_gateway_error():
    async def run():
        def timeout(request):
            raise httpx.ReadTimeout("private-url-token", request=request)

        async with httpx.AsyncClient(transport=httpx.MockTransport(timeout)) as client:
            return await fetch_profile(
                "https://vk.test/token",
                "https://vk.test/user",
                "code",
                "https://app.test/callback",
                client=client,
            )

    with pytest.raises(HTTPException) as error:
        asyncio.run(run())
    assert error.value.status_code == 502
    assert "private-url-token" not in error.value.detail
