from fastapi import FastAPI

app = FastAPI(
    title="LLM Observability Query API",
    version="0.1.0",
    description="Aggregation and query API over the ClickHouse trace store.",
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
