from fastapi import FastAPI, HTTPException

from app.db import get_client

app = FastAPI(
    title="LLM Observability Query API",
    version="0.1.0",
    description="Aggregation and query API over the ClickHouse trace store.",
)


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
