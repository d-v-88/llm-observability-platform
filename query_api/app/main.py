from fastapi import FastAPI, HTTPException

from app.db import get_client
from app.routers import cost, errors, latency, overview, usage

app = FastAPI(
    title="LLM Observability Query API",
    version="0.2.0",
    description="Aggregation and query API over the ClickHouse trace store.",
)

app.include_router(cost.router, prefix="/v1", tags=["cost"])
app.include_router(latency.router, prefix="/v1", tags=["latency"])
app.include_router(usage.router, prefix="/v1", tags=["usage"])
app.include_router(errors.router, prefix="/v1", tags=["errors"])
app.include_router(overview.router, prefix="/v1", tags=["overview"])


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
async def health_db() -> dict[str, object]:
    """Ping ClickHouse and return row counts for the two core tables."""
    try:
        client = get_client()
        spans = client.query("SELECT count() FROM llm_obs.llm_spans").first_row[0]
        traces = client.query("SELECT count() FROM llm_obs.otel_traces").first_row[0]
        return {"status": "ok", "llm_spans": spans, "otel_traces": traces}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
