# Validation evidence / Evidências de validação

Executed locally on Windows with Python 3.12.10 and Node 26.13.1. See machine-readable files alongside this document. Dates and elapsed durations are those recorded by tooling; no historical TCC or business metrics are used.

- `test-results.txt`: backend tests, including auth, DAG validation, concurrency order, approval/denial, retries, timeout, cancellation, budget stop, restart interruption, provider schema checks and seven HTTP-boundary scenarios.
- `benchmark.json`: 10 parallel and 10 sequential demo workflows, real SQLite and TestClient. The provider deliberately sleeps 120 ms per node; results only demonstrate scheduling overhead/concurrency.
- `live-smoke.json`: actual Uvicorn HTTP + WebSocket transport, authenticated handshake and completed events.
- Frontend: TypeScript check and Vite production build passed. npm audit reported zero known vulnerabilities at installation. This is time-specific, not a guarantee.
- Browser review is coordinated separately; do not infer browser coverage from a successful build.

Corrections during review: bounded and validated provider content/token counts; separated token reservations from recorded usage; atomic approval resolution; duplicate workflow-node identifiers after deletion; explicit restart interruption; WebSocket dependency included; distinct document title; payload/host/origin checks.

Not exercised: Docker runtime, real Ollama inference, distributed deployments, monetary accounting or external action tools. Model integration tests mock the provider contract and are identified as such. The public static showcase does not execute the backend.
