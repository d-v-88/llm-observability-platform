# LLM Observability Platform

Self-hostable observability and cost platform for LLM apps. Traces every request end-to-end —
prompt, retrieved context, tool calls, token counts, latency, and cost.

## Quick Start

```bash
# 1. Bring up the local stack (ClickHouse + OTel Collector + Grafana + Query API)
docker compose up -d

# 2. Install Python deps
uv sync

# 3. Run lint / type / tests
uv run ruff check .
uv run mypy .
uv run pytest
```

- **Grafana:** http://localhost:3000 (admin / admin)
- **Query API:** http://localhost:8000/docs
- **OTel Collector:** grpc=4317, http=4318
- **ClickHouse HTTP:** http://localhost:8123

## Build Phases

| Phase | Status | Description |
|-------|--------|-------------|
| 0 | Done | Scaffold — repo layout, docker-compose, tooling config |
| 1 | Next | Instrumentation SDK — LangChain/LangGraph callback handler |
| 2 | — | Trace store + ingestion — ClickHouse schema, cost columns |
| 3 | — | Query API — cost/latency aggregation endpoints |
| 4 | — | Grafana dashboards + alerts, provisioned as code |
| 5 | — | Demo app + instrumentation docs |

## Layout

```
sdk/          instrumentation SDK (llm-obs-sdk)
query_api/    FastAPI aggregation service
demo/         demo instrumented LLM app
dashboards/   Grafana provisioning files
docker/       OTel Collector and ClickHouse init configs
```
