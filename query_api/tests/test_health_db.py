"""Tests for /health/db endpoint — ClickHouse client is mocked."""

from unittest.mock import MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


def _mock_client(spans: int = 0, traces: int = 0) -> MagicMock:
    client = MagicMock()
    client.query.side_effect = lambda sql: MagicMock(
        first_row=[spans if "llm_spans" in sql else traces]
    )
    return client


@pytest.mark.asyncio
async def test_health_db_ok() -> None:
    with patch("app.main.get_client", return_value=_mock_client(spans=5, traces=10)):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            r = await c.get("/health/db")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["llm_spans"] == 5
    assert body["otel_traces"] == 10


@pytest.mark.asyncio
async def test_health_db_503_on_connection_error() -> None:
    broken = MagicMock()
    broken.query.side_effect = ConnectionError("refused")
    with patch("app.main.get_client", return_value=broken):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            r = await c.get("/health/db")
    assert r.status_code == 503
