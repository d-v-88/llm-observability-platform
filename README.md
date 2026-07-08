# LLM Observability & Cost Platform

This project is a practical observability stack for LLM applications that helps you monitor prompts, tool calls, latency, token usage, and cost in one place. It is designed for developers who want to understand and debug their AI workflows locally before scaling them to production.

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

## Why this project is useful

This project shows how to build a self-hosted observability stack for LLM applications. It combines tracing, cost tracking, dashboards, and alerts in one local setup so you can demo production-style monitoring without relying on external SaaS tools.

## Publish it on GitHub

1. Create a new repository on GitHub.
2. In the project folder, run:

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

3. Enable GitHub Actions by pushing the repository. The included workflow will run tests automatically.

## Demo script for others

A simple 5-minute demo flow:

1. Start the stack with Docker.
2. Generate sample traffic with the simulator.
3. Open Grafana and show the dashboards.
4. Explain the architecture: app -> collector -> ClickHouse -> API -> Grafana.
5. Optionally show the interactive demo app with a real API key.

For a more detailed walkthrough, see [docs/demo-guide.md](docs/demo-guide.md).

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
