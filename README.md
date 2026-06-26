# LLM Observability Platform

Self-hostable observability and cost platform for LLM apps. Traces every request end-to-end —
prompt, retrieved context, tool calls, token counts, latency, and cost.

## Quick Start

```bash
# 1. Bring up the local stack (ClickHouse + OTel Collector + Grafana + Query API)
docker compose up -d

# 2. Install Python deps
uv sync

# 3. Simulate traffic (no API key required)
uv run python demo/demo/simulate.py --spans 300 --routes 5

# 4. Open Grafana
open http://localhost:3000   # admin / admin
```

**Endpoints:**
- **Grafana:** http://localhost:3000 (admin / admin)
- **Query API:** http://localhost:8000/docs
- **OTel Collector:** grpc=4317, http=4318
- **ClickHouse HTTP:** http://localhost:8123

---

## Instrumentation (3 lines)

```python
from llm_obs import configure, LlmObsCallbackHandler

tracer = configure(service_name="my-app", otlp_endpoint="http://localhost:4317")
handler = LlmObsCallbackHandler(tracer=tracer, route="/chat")

answer = chain.invoke({"question": "..."}, config={"callbacks": [handler]})
```

Every LLM call, chain step, and tool execution emits a span to ClickHouse via the OTel Collector.
See [docs/instrumentation.md](docs/instrumentation.md) for the full guide.

---

## Build Phases

| Phase | Status | Description |
|-------|--------|-------------|
| 0 | Done | Scaffold — repo layout, docker-compose, tooling config |
| 1 | Done | Instrumentation SDK — LangChain/LangGraph callback handler, pricing table |
| 2 | Done | Trace store + ingestion — ClickHouse schema, MV, OTel Collector wiring |
| 3 | Done | Query API — cost/latency/usage/errors/overview endpoints, 28 tests |
| 4 | Done | Grafana dashboards + alerts, provisioned as code |
| 5 | Done | Demo app, RAG demo, traffic simulator, instrumentation docs |

---

## Architecture

```
LangChain app
    │  LlmObsCallbackHandler (sdk/)
    ▼
OTel Collector (4317/4318)
    │  clickhouse exporter
    ▼
ClickHouse
  ├── otel_traces       raw OTel spans
  ├── llm_spans_mv      materialized view (filter + cast)
  ├── llm_spans         typed LLM span table (cost, latency, tokens)
  └── model_pricing     cost per 1M tokens per model
    │
    ├── Query API (8000)   FastAPI — /v1/cost, /v1/latency, /v1/usage, /v1/errors, /v1/overview
    └── Grafana (3000)     overview dashboard + alerts dashboard
```

---

## Layout

```
sdk/           instrumentation SDK (llm-obs-sdk)
  llm_obs/
    handler.py   LlmObsCallbackHandler
    pricing.py   22-model cost table
    tracer.py    configure() — BatchSpanProcessor + OTLP export
    attributes.py  OTel attribute constants

query_api/     FastAPI aggregation service
  app/
    routers/   cost, latency, usage, errors, overview

demo/          demo apps and traffic simulator
  demo/
    app.py       LangChain demo (needs OPENAI_API_KEY)
    rag_demo.py  RAG demo with context capture
    simulate.py  offline traffic simulator (no API key needed)

dashboards/    Grafana provisioning (datasources + JSON dashboards)
docker/        OTel Collector config, ClickHouse init SQL
docs/          instrumentation guide
```

---

## Running Tests

```bash
uv run pytest               # all 52 tests
uv run pytest sdk/          # SDK tests only (24)
uv run pytest query_api/    # Query API tests (28)
```
