"""GET /v1/latency — p50/p95/p99 latency percentiles over time."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from clickhouse_connect.driver.client import Client
from fastapi import APIRouter, Depends, Query

from app.deps import get_db
from app.schemas import LatencyPoint

router = APIRouter()

_GRANULARITY = {
    "hour": "toStartOfHour",
    "day": "toStartOfDay",
    "week": "toStartOfWeek",
}


@router.get("/latency", response_model=list[LatencyPoint])
async def get_latency(
    client: Annotated[Client, Depends(get_db)],
    from_ts: datetime | None = Query(default=None),
    to_ts: datetime | None = Query(default=None),
    granularity: Literal["hour", "day", "week"] = Query(default="hour"),
    route: str | None = Query(default=None),
    model: str | None = Query(default=None),
) -> list[LatencyPoint]:
    now = datetime.now(UTC)
    _from = from_ts or (now - timedelta(hours=24))
    _to = to_ts or now

    ts_fn = _GRANULARITY[granularity]
    params: dict = {"from_ts": _from, "to_ts": _to}

    extra = ""
    if route is not None:
        extra += " AND route = {route:String}"
        params["route"] = route
    if model is not None:
        extra += " AND model = {model:String}"
        params["model"] = model

    sql = f"""
        SELECT
            {ts_fn}(timestamp)                          AS ts,
            route,
            model,
            coalesce(quantileOrNull(0.5)(latency_ms), 0)   AS p50_ms,
            coalesce(quantileOrNull(0.95)(latency_ms), 0)  AS p95_ms,
            coalesce(quantileOrNull(0.99)(latency_ms), 0)  AS p99_ms,
            count()                                     AS count
        FROM llm_obs.llm_spans
        WHERE timestamp >= {{from_ts:DateTime}}
          AND timestamp <= {{to_ts:DateTime}}
          {extra}
        GROUP BY ts, route, model
        ORDER BY ts, route, model
    """
    rows = list(client.query(sql, parameters=params).named_results())
    return [LatencyPoint(**r) for r in rows]
