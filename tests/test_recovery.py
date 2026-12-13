import asyncio
import time

from fastapi.testclient import TestClient

from backend import engine, storage
from backend.main import app


def test_restart_marks_unfinished_runs_interrupted(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "restart.sqlite3"))
    storage.initialize()
    storage.execute(
        "INSERT INTO runs(id,workflow_id,task,status,mode,budget,created,updated) VALUES(?,?,?,?,?,?,?,?)",
        (
            "unfinished",
            "starter",
            "Restart test",
            "running",
            "demo",
            4096,
            engine.now(),
            engine.now(),
        ),
    )
    with TestClient(app):
        assert (
            storage.rows("SELECT status FROM runs WHERE id='unfinished'")[0]["status"]
            == "interrupted"
        )


def test_timeout_stops_run(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "timeout.sqlite3"))

    async def slow(*args):
        await asyncio.sleep(3)
        return "unreachable", 1, "test"

    monkeypatch.setattr(engine, "model_call", slow)
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer " + client.post("/auth/demo").json()["token"]
        wf = client.post(
            "/workflows",
            json={
                "name": "Timeout",
                "nodes": [
                    {
                        "id": "slow",
                        "agent_id": "review",
                        "timeout_seconds": 1,
                        "retries": 0,
                    }
                ],
            },
        ).json()["id"]
        run = client.post("/runs", json={"workflow_id": wf, "task": "Timeout test"}).json()["id"]
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            result = client.get("/runs").json()[0]
            if result["status"] == "failed":
                break
            time.sleep(0.05)
        assert result["status"] == "failed"
        assert any(
            e["kind"] == "retry" and e["payload"]["error"] == "TimeoutError"
            for e in client.get(f"/runs/{run}/events").json()
        )
