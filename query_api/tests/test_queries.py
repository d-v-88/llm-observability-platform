"""Tests for /v1/* query endpoints — ClickHouse is fully mocked."""

from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.deps import get_db
from app.main import app

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_NOW = datetime(2025, 1, 15, 12, 0, 0)
_FROM = _NOW - timedelta(hours=1)


def _result(rows: list[dict]) -> MagicMock:
    """Mock a clickhouse_connect QueryResult."""
    r = MagicMock()
    r.named_results.return_value = iter(rows)
    r.first_row = list(rows[0].values()) if rows else None
    return r


def _client(*results: MagicMock) -> MagicMock:
    c = MagicMock()
    c.query.side_effect = list(results)
    return c


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def clear_overrides() -> None:  # type: ignore[return]
    yield
    app.dependency_overrides.clear()


def override_db(mock: MagicMock) -> None:
    app.dependency_overrides[get_db] = lambda: mock


# ---------------------------------------------------------------------------
# /v1/cost
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_cost_empty() -> None:
    override_db(_client(_result([])))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/cost")
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.asyncio
async def test_cost_rows() -> None:
    rows = [
        {"ts": _FROM, "route": "/chat", "model": "gpt-4o", "cost_usd": 0.005, "span_count": 3},
        {"ts": _FROM, "route": "/chat", "model": "gpt-4o-mini", "cost_usd": 0.001, "span_count": 7},
    ]
    override_db(_client(_result(rows)))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/cost")
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 2
    assert body[0]["route"] == "/chat"
    assert body[0]["cost_usd"] == pytest.approx(0.005)
    assert body[0]["span_count"] == 3


@pytest.mark.asyncio
async def test_cost_route_filter_passes_param() -> None:
    mock = _client(_result([]))
    override_db(mock)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        await c.get("/v1/cost", params={"route": "/search", "granularity": "day"})
    call_sql: str = mock.query.call_args[0][0]
    assert "route = {route:String}" in call_sql
    assert "toStartOfDay" in call_sql


# ---------------------------------------------------------------------------
# /v1/latency
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_latency_rows() -> None:
    rows = [
        {"ts": _FROM, "route": "/chat", "model": "gpt-4o",
         "p50_ms": 210.0, "p95_ms": 450.0, "p99_ms": 900.0, "count": 50},
    ]
    override_db(_client(_result(rows)))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/latency")
    assert r.status_code == 200
    body = r.json()
    assert body[0]["p95_ms"] == pytest.approx(450.0)
    assert body[0]["count"] == 50


@pytest.mark.asyncio
async def test_latency_uses_quantileOrNull() -> None:
    mock = _client(_result([]))
    override_db(mock)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        await c.get("/v1/latency")
    call_sql: str = mock.query.call_args[0][0]
    assert "quantileOrNull" in call_sql


# ---------------------------------------------------------------------------
# /v1/usage
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_usage_rows() -> None:
    rows = [
        {"ts": _FROM, "route": "/chat", "model": "gpt-4o",
         "input_tokens": 1000, "output_tokens": 300, "total_tokens": 1300},
    ]
    override_db(_client(_result(rows)))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/usage")
    assert r.status_code == 200
    assert r.json()[0]["total_tokens"] == 1300


# ---------------------------------------------------------------------------
# /v1/errors
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_errors_empty() -> None:
    override_db(_client(_result([])))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/errors")
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.asyncio
async def test_errors_rate_computed() -> None:
    rows = [{"route": "/chat", "model": "gpt-4o", "total": 100, "errors": 5, "error_rate": 0.05}]
    override_db(_client(_result(rows)))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/errors")
    assert r.json()[0]["error_rate"] == pytest.approx(0.05)


# ---------------------------------------------------------------------------
# /v1/overview
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_overview_no_data() -> None:
    mock = MagicMock()
    mock.query.return_value.first_row = [0, 0.0, 0, 0, 0.0, 0.0]
    override_db(mock)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/overview")
    assert r.status_code == 200
    body = r.json()
    assert body["span_count"] == 0
    assert body["total_cost_usd"] == 0.0


@pytest.mark.asyncio
async def test_overview_with_data() -> None:
    mock = MagicMock()
    mock.query.return_value.first_row = [42, 1.23, 50000, 15000, 320.5, 0.02]
    override_db(mock)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/overview")
    body = r.json()
    assert body["span_count"] == 42
    assert body["total_cost_usd"] == pytest.approx(1.23)
    assert body["total_input_tokens"] == 50000
    assert body["p95_latency_ms"] == pytest.approx(320.5)
    assert body["error_rate"] == pytest.approx(0.02)


# ---------------------------------------------------------------------------
# Query param validation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_invalid_granularity_rejected() -> None:
    override_db(_client(_result([])))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/v1/cost", params={"granularity": "minute"})
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_model_filter_passes_param() -> None:
    mock = _client(_result([]))
    override_db(mock)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        await c.get("/v1/usage", params={"model": "gpt-4o"})
    call_sql: str = mock.query.call_args[0][0]
    assert "model = {model:String}" in call_sql
