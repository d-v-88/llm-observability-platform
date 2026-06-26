"""GET /v1/errors — error counts and rates per route/model."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from clickhouse_connect.driver.client import Client
from fastapi import APIRouter, Depends, Query

from app.deps import get_db
from app.schemas import ErrorPoint

router = APIRouter()

# StatusCode written by the OTel SDK on error spans
_ERROR_STATUS = "STATUS_CODE_ERROR"


@router.get("/errors", response_model=list[ErrorPoint])
async def get_errors(
    client: Annotated[Client, Depends(get_db)],
    from_ts: datetime | None = Query(default=None),
    to_ts: datetime | None = Query(default=None),
    route: str | None = Query(default=None),
    model: str | None = Query(default=None),
) -> list[ErrorPoint]:
    now = datetime.now(UTC)
    _from = from_ts or (now - timedelta(hours=24))
    _to = to_ts or now

    params: dict = {"from_ts": _from, "to_ts": _to, "err_status": _ERROR_STATUS}

    extra = ""
    if route is not None:
        extra += " AND route = {route:String}"
        params["route"] = route
    if model is not None:
        extra += " AND model = {model:String}"
        params["model"] = model

    sql = f"""
        SELECT
            route,
            model,
            count()                                             AS total,
            countIf(status_code = {{err_status:String}})        AS errors,
            if(count() > 0,
               countIf(status_code = {{err_status:String}}) / count(),
               0.0)                                            AS error_rate
        FROM llm_obs.llm_spans
        WHERE timestamp >= {{from_ts:DateTime}}
          AND timestamp <= {{to_ts:DateTime}}
          {extra}
        GROUP BY route, model
        ORDER BY error_rate DESC, total DESC
    """
    rows = list(client.query(sql, parameters=params).named_results())
    return [ErrorPoint(**r) for r in rows]
