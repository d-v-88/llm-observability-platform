"""GET /v1/cost — per-route/model cost breakdown over time."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from clickhouse_connect.driver.client import Client
from fastapi import APIRouter, Depends, Query

from app.deps import get_db
from app.schemas import CostPoint

router = APIRouter()

_GRANULARITY = {
    "hour": "toStartOfHour",
    "day": "toStartOfDay",
    "week": "toStartOfWeek",
}


@router.get("/cost", response_model=list[CostPoint])
async def get_cost(
    client: Annotated[Client, Depends(get_db)],
    from_ts: datetime | None = Query(default=None, description="Start of window (default: 24 h ago)"),
    to_ts: datetime | None = Query(default=None, description="End of window (default: now)"),
    granularity: Literal["hour", "day", "week"] = Query(default="hour"),
    route: str | None = Query(default=None),
    model: str | None = Query(default=None),
) -> list[CostPoint]:
    now = datetime.now(UTC)
    _from = from_ts or (now - timedelta(hours=24))
    _to = to_ts or now

    ts_fn = _GRANULARITY[granularity]
    params: dict = {"from_ts": _from, "to_ts": _to}

    # Build optional filter clauses from literals — safe to concatenate
    extra = ""
    if route is not None:
        extra += " AND route = {route:String}"
        params["route"] = route
    if model is not None:
        extra += " AND model = {model:String}"
        params["model"] = model

    sql = f"""
        SELECT
            {ts_fn}(timestamp)              AS ts,
            route,
            model,
            sum(coalesce(cost_usd, 0))      AS cost_usd,
            count()                          AS span_count
        FROM llm_obs.llm_spans
        WHERE timestamp >= {{from_ts:DateTime}}
          AND timestamp <= {{to_ts:DateTime}}
          {extra}
        GROUP BY ts, route, model
        ORDER BY ts, route, model
    """
    rows = list(client.query(sql, parameters=params).named_results())
    return [CostPoint(**r) for r in rows]
