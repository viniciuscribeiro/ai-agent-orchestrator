# Architecture / Arquitetura

```mermaid
flowchart LR
  UI[React + TypeScript / ATLAS] -->|Bearer HTTP| API[FastAPI + bounded request guard]
  UI <-->|Authenticated WebSocket| EVENTS[Persistent event reader]
  API --> DAG[Validated DAG scheduler / asyncio]
  DAG --> GATE[Human approval gate]
  GATE --> PROVIDER{Provider}
  PROVIDER --> DEMO[Deterministic demo]
  PROVIDER --> OLLAMA[Configured local Ollama]
  DAG --> TOOL[Allowlisted word-count tool]
  API --> DB[(SQLite WAL / schema v1)]
  DAG --> DB
  EVENTS --> DB
```

`models.py` validates typed requests and cycle-free workflows. `storage.py` owns short SQLite transactions. `engine.py` schedules DAG layers with bounded node retries and approval futures. `main.py` exposes authentication, configuration, history and streaming. The root request guard applies host validation, body bounds and content-free structured timing logs.

Independent nodes within each ready layer run concurrently. Layers introduce a synchronization barrier: a later node waits for its dependencies and the current layer to finish. This is intentional and simpler than a distributed scheduler. Five active workflows maximum; twelve nodes per graph. Approval expires after 300 seconds. A failed node prevents dependent layers from starting.

SQLite is chosen for a zero-service local demo; PostgreSQL and Redis would add operational cost without improving this single-process use case. There is no distributed locking or multi-worker correctness guarantee. Run one Uvicorn worker.

Schema version 1 is installed idempotently. Future schema changes require a new explicit migration; creating tables is not a general migration framework. Local data is excluded from version control. Logs/events and snapshots are persistent, but approvals and active Python tasks are not.
