"""Checks actual HTTP + WebSocket against a running local server."""

import asyncio
import json
from pathlib import Path

import httpx
from websockets.asyncio.client import connect


async def main():
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8101", trust_env=False) as client:
        token = (await client.post("/auth/demo")).json()["token"]
        client.headers["Authorization"] = "Bearer " + token
        wf = (
            await client.post(
                "/workflows",
                json={
                    "name": "Live transport smoke",
                    "nodes": [{"id": "live", "agent_id": "research"}],
                },
            )
        ).json()["id"]
        run = (
            await client.post(
                "/runs",
                json={"workflow_id": wf, "task": "Verify HTTP and WebSocket transport"},
            )
        ).json()["id"]
        async with connect(
            f"ws://127.0.0.1:8101/ws/runs/{run}", origin="http://127.0.0.1:8101"
        ) as socket:
            await socket.send(json.dumps({"token": token}))
            events = []
            for _ in range(20):
                events.extend(json.loads(await asyncio.wait_for(socket.recv(), 5)))
                if any(
                    e["kind"] == "status" and e["payload"]["status"] == "completed" for e in events
                ):
                    break
            assert any(e["kind"] == "completed" for e in events)
            report = {
                "http": "passed",
                "websocket": "passed",
                "events_received": len(events),
                "run_status": "completed",
            }
            Path("docs/live-smoke.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(json.dumps(report))


if __name__ == "__main__":
    asyncio.run(main())
