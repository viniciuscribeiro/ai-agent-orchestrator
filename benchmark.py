"""Reproducible offline DAG benchmark. Does not benchmark LLM quality or network."""

import json
import platform
import statistics
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

from backend import storage
from backend.main import app


def main():
    with tempfile.TemporaryDirectory() as folder:
        storage.DB_PATH = str(Path(folder) / "benchmark.sqlite3")
        with TestClient(app) as client:
            token = client.post("/auth/demo").json()["token"]
            client.headers["Authorization"] = "Bearer " + token
            results = {}
            for mode in ("parallel", "sequential"):
                nodes = [
                    {"id": "a", "agent_id": "research"},
                    {
                        "id": "b",
                        "agent_id": "review",
                        "depends_on": ["a"] if mode == "sequential" else [],
                    },
                ]
                wf = client.post("/workflows", json={"name": mode, "nodes": nodes}).json()["id"]
                latencies = []
                for _ in range(10):
                    started = time.perf_counter()
                    run = client.post(
                        "/runs",
                        json={
                            "workflow_id": wf,
                            "task": "Evaluate synthetic evidence and report limitations",
                            "mode": "demo",
                        },
                    ).json()["id"]
                    deadline = time.monotonic() + 10
                    while time.monotonic() < deadline:
                        record = next(row for row in client.get("/runs").json() if row["id"] == run)
                        if record["status"] in {"completed", "failed"}:
                            break
                        time.sleep(0.01)
                    assert record["status"] == "completed"
                    latencies.append((time.perf_counter() - started) * 1000)
                results[mode] = {
                    "runs": len(latencies),
                    "median_ms": round(statistics.median(latencies), 3),
                    "p95_ms": round(sorted(latencies)[-1], 3),
                    "throughput_runs_per_second": round(1000 / statistics.mean(latencies), 3),
                }
            report = {
                "scope": "In-process TestClient, real SQLite, deterministic demo provider with 120ms simulated per-node delay. No model-quality measurement.",
                "python": platform.python_version(),
                "platform": platform.system(),
                "results": results,
            }
    Path("docs/benchmark.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
