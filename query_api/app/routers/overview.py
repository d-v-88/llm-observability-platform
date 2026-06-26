"""GET /v1/overview — single-row dashboard summary for a time window."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from clickhouse_connect.driver.client import Client
from fastapi import APIRouter, Depends, Query

from app.deps import get_db
from app.schemas import Overview

router = APIRouter()

_ERROR_STATUS = "STATUS_CODE_ERROR"


@router.get("/overview", response_model=Overview)
async def get_overview(
    client: Annotated[Client, Depends(get_db)],
    from_ts: datetime | None = Query(default=None),
    to_ts: datetime | None = Query(default=None),
) -> Overview:
    now = datetime.now(UTC)
    _from = from_ts or (now - timedelta(hours=24))
    _to = to_ts or now

    params: dict = {"from_ts": _from, "to_ts": _to, "err_status": _ERROR_STATUS}

    sql = """
        SELECT
            count()                                                     AS span_count,
            sum(coalesce(cost_usd, 0))                                  AS total_cost_usd,
            sum(input_tokens)                                           AS total_input_tokens,
            sum(output_tokens)                                          AS total_output_tokens,
            coalesce(quantileOrNull(0.95)(latency_ms), 0)              AS p95_latency_ms,
            if(count() > 0,
               countIf(status_code = {err_status:String}) / count(),
               0.0)                                                    AS error_rate
        FROM llm_obs.llm_spans
        WHERE timestamp >= {from_ts:DateTime}
          AND timestamp <= {to_ts:DateTime}
    """
    row = client.query(sql, parameters=params).first_row
    if row is None:
        span_count = 0
    else:
        span_count = int(row[0])

    if span_count == 0:
        return Overview(
            from_ts=_from,
            to_ts=_to,
            span_count=0,
            total_cost_usd=0.0,
            total_input_tokens=0,
            total_output_tokens=0,
            p95_latency_ms=0.0,
            error_rate=0.0,
        )

    return Overview(
        from_ts=_from,
        to_ts=_to,
        span_count=span_count,
        total_cost_usd=float(row[1] or 0),
        total_input_tokens=int(row[2] or 0),
        total_output_tokens=int(row[3] or 0),
        p95_latency_ms=float(row[4] or 0),
        error_rate=float(row[5] or 0),
    )
