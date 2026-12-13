# ATLAS — AI Agent Orchestrator

![ATLAS](docs/portfolio-banner.svg)

[Português](README.md) · [Architecture](docs/architecture.md) · [Validation](docs/validation.md)

An independent AI-assisted engineering portfolio project by Vinícius Cordeiro Ribeiro. Configure specialists, connect dependency-aware workflows and supervise execution through human approval, persistent traces and real-time events.

## Implemented scope

Agent creation; visual card-based DAG editor; parallel independent nodes and sequential dependencies; coordinator synthesis; persistent outputs and history; approval/denial; cancellation; retries and timeouts; WebSocket event streaming; token usage and soft budget accounting; a safe local word-count tool; configurable Ollama chat integration. Responsive React/TypeScript interface with light/dark themes and actionable states.

**Demo mode is deterministic, not LLM inference.** It executes the real scheduler with a simulated 120 ms provider delay. Ollama mode makes actual HTTP requests and fails explicitly if unavailable. Real Ollama inference was not run during this delivery; provider contracts were tested with controlled responses.

## Quick start

Python 3.12 and compatible Node.js 24+ are required. Tested on Windows with Python 3.12.10 and Node 26.13.1.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
cd frontend
npm ci
npm run build
cd ..
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8101
```

Windows: use `py -3.12` and `.venv\Scripts\python.exe`. Open **http://127.0.0.1:8101** and enter the local demo. OpenAPI: `/docs`. For frontend development use `npm run dev` on port 5101; Vite proxies API requests. `docker compose up --build` is supplied but was not tested because Docker was unavailable.

Run the starter workflow, approve `synthesis`, inspect events and open persistent memory. Create new agents or edit a new graph in Workflow studio. Set `OLLAMA_BASE_URL` and `OLLAMA_MODEL` in the server environment for local models. `.env.example` is documentation; `.env` is not automatically loaded.

## Verification

```sh
.venv/bin/python -m pytest -q
.venv/bin/python benchmark.py
# Running local server required:
.venv/bin/python smoke_live.py
```

See [raw benchmark](docs/benchmark.json), [live transport smoke](docs/live-smoke.json) and [test output](docs/test-results.txt). Benchmarks use an in-process TestClient and synthetic deterministic provider; they do not measure production performance or model quality.

## Architecture and limits

FastAPI + asyncio DAG engine + SQLite/WAL + React/Vite. Versioned initial schema in `backend/storage.py`. No PostgreSQL, Redis, LangGraph or distributed durable workers. Interrupted runs are marked on restart; exact checkpoint continuation is not implemented. Persistent historical memory is inspectable but not automatically injected into new runs. Graph editing uses cards/dependency selection rather than drag-and-drop. Tools are allowlisted and cannot execute arbitrary code.

Local shared workspace, not multi-tenant production software. Demo authentication grants workspace access and must not be internet exposed. Set `DEMO_MODE=false` and a random server-side `API_KEY` for restricted local use. HTTP bodies are bounded, host/origin checks apply, tokens are absent from URLs and structured logs avoid content/secrets. Token budgeting is a **soft estimate**, not a spending guarantee; provider usage may exceed reservations. No currency billing, SSO, RBAC or exported distributed tracing.

Code/synthetic data: MIT. Third-party libraries retain their licenses. Optional Google Fonts use SIL OFL and local fallbacks. No model weights or private documents are bundled. The static showcase is documentation, not a hosted backend. No paid service was contracted.


## Demonstração visual / Visual demonstration

![Recorded local API results, rendered offline](docs/site/demo.gif)

Visualização offline de chamadas reais à API local, não captura de tela nem backend público. / Offline rendering of recorded local API calls, not a frontend screenshot or hosted backend. See [coordinator review](docs/coordinator-review.md).
