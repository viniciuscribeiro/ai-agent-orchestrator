import asyncio
import json
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import (
    Depends,
    FastAPI,
    Header,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import engine
from . import storage as db
from .http_guard import HttpGuard
from .models import AgentInput, ApprovalInput, RunInput, WorkflowInput

# API key is server-side only. Demo sessions are ephemeral and explicitly local.
sessions: set[str] = set()


def authorized(authorization: str = Header(default="")):
    token = authorization.removeprefix("Bearer ")
    configured = os.getenv("API_KEY", "")
    if not token or not (
        token in sessions or (configured and secrets.compare_digest(token, configured))
    ):
        raise HTTPException(401, "Authentication required")


def seed():
    if not db.rows("SELECT id FROM agents LIMIT 1"):
        for id_, name, role, prompt in [
            (
                "coordinator",
                "Atlas",
                "Coordenador",
                "Decompose the task into a concise evidence-based plan.",
            ),
            (
                "research",
                "Vega",
                "Pesquisa",
                "Research the task using only provided information. Clearly identify missing evidence.",
            ),
            (
                "review",
                "Sentinel",
                "Revisor de risco",
                "Review risks and limitations; do not invent facts.",
            ),
        ]:
            db.execute("INSERT INTO agents VALUES(?,?,?,?)", (id_, name, role, prompt))
        wf = WorkflowInput(
            name="Research & review",
            nodes=[
                {"id": "research", "agent_id": "research"},
                {"id": "review", "agent_id": "review", "tool": "word_count"},
                {
                    "id": "synthesis",
                    "agent_id": "coordinator",
                    "depends_on": ["research", "review"],
                    "approval": True,
                },
            ],
        )
        db.execute(
            "INSERT INTO workflows VALUES(?,?,?)",
            ("starter", wf.name, db.encode(wf.model_dump())),
        )


@asynccontextmanager
async def lifespan(app):
    db.initialize()
    db.execute("UPDATE runs SET status='interrupted' WHERE status IN ('queued','running')")
    seed()
    yield
    running = list(engine.tasks.values())
    for task in running:
        task.cancel()
    await asyncio.gather(*running, return_exceptions=True)


app = FastAPI(title="AI Agent Orchestrator", version="0.1.0", lifespan=lifespan)
app.add_middleware(HttpGuard, max_body_bytes=1_000_000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5101", "http://127.0.0.1:5101"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "storage": "sqlite",
        "demo": os.getenv("DEMO_MODE", "true").lower() == "true",
    }


@app.post("/auth/demo")
def demo_session():
    if os.getenv("DEMO_MODE", "true").lower() != "true":
        raise HTTPException(403, "Demo access disabled")
    if len(sessions) >= 100:
        sessions.pop()
    token = secrets.token_urlsafe(32)
    sessions.add(token)
    return {
        "token": token,
        "warning": "Shared local demonstration workspace; do not expose publicly.",
    }


@app.get("/agents", dependencies=[Depends(authorized)])
def agents():
    return db.rows("SELECT * FROM agents ORDER BY name")


@app.post("/agents", dependencies=[Depends(authorized)], status_code=201)
def create_agent(body: AgentInput):
    id_ = uuid4().hex
    db.execute("INSERT INTO agents VALUES(?,?,?,?)", (id_, body.name, body.role, body.prompt))
    return {"id": id_, **body.model_dump()}


@app.get("/workflows", dependencies=[Depends(authorized)])
def workflows():
    return [
        {"id": row["id"], **json.loads(row["definition"])}
        for row in db.rows("SELECT * FROM workflows")
    ]


@app.post("/workflows", dependencies=[Depends(authorized)], status_code=201)
def create_workflow(body: WorkflowInput):
    existing = {row["id"] for row in db.rows("SELECT id FROM agents")}
    if any(node.agent_id not in existing for node in body.nodes):
        raise HTTPException(422, "Unknown agent")
    id_ = uuid4().hex
    db.execute(
        "INSERT INTO workflows VALUES(?,?,?)",
        (id_, body.name, db.encode(body.model_dump())),
    )
    return {"id": id_, **body.model_dump()}


@app.get("/runs", dependencies=[Depends(authorized)])
def runs():
    return db.rows("SELECT * FROM runs ORDER BY created DESC LIMIT 100")


@app.post("/runs", dependencies=[Depends(authorized)], status_code=202)
async def create_run(body: RunInput):
    workflows = db.rows("SELECT definition FROM workflows WHERE id=?", (body.workflow_id,))
    if not workflows:
        raise HTTPException(404, "Workflow not found")
    if len(engine.tasks) >= 5:
        raise HTTPException(429, "Maximum five simultaneous runs")
    id_ = uuid4().hex
    now = engine.now()
    db.execute(
        "INSERT INTO runs(id,workflow_id,task,status,mode,budget,created,updated) VALUES(?,?,?,?,?,?,?,?)",
        (
            id_,
            body.workflow_id,
            body.task,
            "queued",
            body.mode,
            body.token_budget,
            now,
            now,
        ),
    )
    engine.tasks[id_] = asyncio.create_task(
        engine.run_workflow(id_, json.loads(workflows[0]["definition"]), body.model_dump())
    )
    return {"id": id_, "status": "queued"}


@app.get("/runs/{run_id}/events", dependencies=[Depends(authorized)])
def events(run_id: str, after: int = 0):
    return [
        {**row, "payload": json.loads(row["payload"])}
        for row in db.rows(
            "SELECT * FROM events WHERE run_id=? AND id>? ORDER BY id", (run_id, after)
        )
    ]


@app.post("/runs/{run_id}/approve/{node_id}", dependencies=[Depends(authorized)])
async def approve(run_id: str, node_id: str, body: ApprovalInput):
    future = engine.approvals.get((run_id, node_id))
    if future is None or future.done():
        raise HTTPException(409, "No pending approval")
    future.set_result(body.approved)
    engine.emit(run_id, node_id, "approval_resolved", body.model_dump())
    return {"accepted": True}


@app.post("/runs/{run_id}/cancel", dependencies=[Depends(authorized)])
async def cancel(run_id: str):
    task = engine.tasks.get(run_id)
    if task is None:
        raise HTTPException(409, "Run is not active")
    task.cancel()
    return {"accepted": True}


@app.get("/memory", dependencies=[Depends(authorized)])
def memory():
    return db.rows("SELECT * FROM memory ORDER BY id DESC LIMIT 100")


@app.websocket("/ws/runs/{run_id}")
async def stream(websocket: WebSocket, run_id: str):
    if websocket.headers.get("origin") not in {
        "http://localhost:5101",
        "http://127.0.0.1:5101",
        "http://localhost:8101",
        "http://127.0.0.1:8101",
    }:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        handshake = await asyncio.wait_for(websocket.receive_json(), 5)
        if not isinstance(handshake, dict):
            await websocket.close(code=1008)
            return
        try:
            authorized("Bearer " + str(handshake.get("token", "")))
        except HTTPException:
            await websocket.close(code=1008)
            return
        cursor = 0
        while True:
            batch = events(run_id, cursor)
            if batch:
                await websocket.send_json(batch)
                cursor = batch[-1]["id"]
                if any(
                    event["kind"] == "status"
                    and event["payload"].get("status")
                    in {"completed", "failed", "cancelled", "interrupted"}
                    for event in batch
                ):
                    await websocket.close(code=1000)
                    return
            # Receive disconnects even while no new events are emitted. Otherwise
            # idle streams survive page navigation and block graceful shutdown.
            try:
                message = await asyncio.wait_for(websocket.receive(), 0.25)
                if message["type"] == "websocket.disconnect":
                    return
            except asyncio.TimeoutError:
                pass
    except (WebSocketDisconnect, asyncio.TimeoutError, RuntimeError):
        return


frontend = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend.exists():
    app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
