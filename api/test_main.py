import asyncio

import httpx

from api.main import app


async def request_health(method: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, "/api/health")


def test_health_contract():
    response = asyncio.run(request_health("GET"))
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "insightiq"}


def test_health_rejects_writes():
    assert asyncio.run(request_health("POST")).status_code == 405
