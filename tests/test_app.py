import time

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import engine, storage
from backend.main import app, sessions


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", str(tmp_path / "test.sqlite3"))
    monkeypatch.setenv("DEMO_MODE", "true")
    sessions.clear()
    with TestClient(app) as c:
        token = c.post("/auth/demo").json()["token"]
        c.headers["Authorization"] = "Bearer " + token
        yield c


def wait_run(client, run_id, state="completed", timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = next(r for r in client.get("/runs").json() if r["id"] == run_id)
        if result["status"] == state:
            return result
        time.sleep(0.02)
    raise AssertionError(f"Run did not reach {state}: {result}")


def workflow(client, nodes):
    response = client.post("/workflows", json={"name": "Test workflow", "nodes": nodes})
    assert response.status_code == 201
    return response.json()["id"]


def test_auth_required(client):
    assert client.get("/agents", headers={"Authorization": ""}).status_code == 401


def test_demo_disabled(client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    assert client.post("/auth/demo").status_code == 403


def test_agent_and_workflow_persist(client):
    agent = client.post(
        "/agents", json={"name": "Tester", "role": "QA", "prompt": "Review evidence"}
    )
    assert agent.status_code == 201
    assert any(a["id"] == agent.json()["id"] for a in client.get("/agents").json())


@pytest.mark.parametrize(
    "nodes",
    [
        [{"id": "a", "agent_id": "research", "depends_on": ["a"]}],
        [
            {"id": "a", "agent_id": "research", "depends_on": ["b"]},
            {"id": "b", "agent_id": "review", "depends_on": ["a"]},
        ],
        [{"id": "a", "agent_id": "research"}, {"id": "a", "agent_id": "review"}],
        [{"id": "a", "agent_id": "research", "depends_on": ["missing"]}],
        [{"id": "a", "agent_id": "missing"}],
    ],
)
def test_invalid_graph_rejected(client, nodes):
    assert client.post("/workflows", json={"name": "Invalid", "nodes": nodes}).status_code == 422


def test_parallel_nodes_and_dependency_order(client):
    wf = workflow(
        client,
        [
            {"id": "a", "agent_id": "research"},
            {"id": "b", "agent_id": "review"},
            {"id": "c", "agent_id": "coordinator", "depends_on": ["a", "b"]},
        ],
    )
    run = client.post(
        "/runs", json={"workflow_id": wf, "task": "Test evidence", "token_budget": 4096}
    ).json()["id"]
    result = wait_run(client, run)
    events = client.get(f"/runs/{run}/events").json()
    starts = {e["node_id"]: e["id"] for e in events if e["kind"] == "started"}
    ends = {e["node_id"]: e["id"] for e in events if e["kind"] == "completed"}
    assert max(starts["a"], starts["b"]) < min(ends["a"], ends["b"])
    assert starts["c"] > max(ends["a"], ends["b"])
    assert result["tokens"] > 0
    assert len(client.get("/memory").json()) == 3


@pytest.mark.parametrize("approved, final", [(True, "completed"), (False, "failed")])
def test_human_approval(client, approved, final):
    wf = workflow(client, [{"id": "gate", "agent_id": "review", "approval": True}])
    run = client.post("/runs", json={"workflow_id": wf, "task": "Await approval"}).json()["id"]
    for _ in range(100):
        if (run, "gate") in engine.approvals:
            break
        time.sleep(0.01)
    assert client.post(f"/runs/{run}/approve/gate", json={"approved": approved}).status_code == 200
    wait_run(client, run, final)
    assert client.post(f"/runs/{run}/approve/gate", json={"approved": approved}).status_code == 409


def test_retry_then_recovery(client, monkeypatch):
    calls = []

    async def flaky(*args):
        calls.append(1)
        if len(calls) == 1:
            raise httpx.ConnectError("temporary")
        return "Recovered", 20, "test"

    monkeypatch.setattr(engine, "model_call", flaky)
    wf = workflow(client, [{"id": "a", "agent_id": "research", "retries": 1}])
    run = client.post("/runs", json={"workflow_id": wf, "task": "Retry test"}).json()["id"]
    wait_run(client, run)
    assert len(calls) == 2
    assert any(e["kind"] == "retry" for e in client.get(f"/runs/{run}/events").json())


def test_cancel_pending_approval(client):
    run = client.post("/runs", json={"workflow_id": "starter", "task": "Cancellation test"}).json()[
        "id"
    ]
    wait_run(client, run, "running")
    assert client.post(f"/runs/{run}/cancel").status_code == 200
    wait_run(client, run, "cancelled")


def test_budget_stop(client, monkeypatch):
    async def expensive(*args):
        return "Expensive output", 5000, "provider_reported"

    monkeypatch.setattr(engine, "model_call", expensive)
    wf = workflow(client, [{"id": "a", "agent_id": "research"}])
    run = client.post(
        "/runs", json={"workflow_id": wf, "task": "Budget test", "token_budget": 128}
    ).json()["id"]
    result = wait_run(client, run, "failed")
    assert result["tokens"] == 5000
    assert client.get("/memory").json() == []


def test_websocket_receives_events(client):
    wf = workflow(client, [{"id": "a", "agent_id": "research"}])
    run = client.post("/runs", json={"workflow_id": wf, "task": "WebSocket test"}).json()["id"]
    with client.websocket_connect(
        f"/ws/runs/{run}", headers={"origin": "http://localhost:8101"}
    ) as ws:
        ws.send_json({"token": client.headers["Authorization"].removeprefix("Bearer ")})
        assert isinstance(ws.receive_json(), list)


def test_failed_provider_does_not_expose_details(client, monkeypatch):
    async def failed(*args):
        raise httpx.ConnectError("sensitive internal endpoint")

    monkeypatch.setattr(engine, "model_call", failed)
    wf = workflow(client, [{"id": "a", "agent_id": "research", "retries": 0}])
    run = client.post("/runs", json={"workflow_id": wf, "task": "Failure test"}).json()["id"]
    wait_run(client, run, "failed")
    assert "sensitive" not in client.get(f"/runs/{run}/events").text
