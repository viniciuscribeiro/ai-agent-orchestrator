import asyncio

from backend import main


def test_idle_stream_observes_client_disconnect(monkeypatch):
    class Socket:
        headers = {"origin": "http://127.0.0.1:8101"}

        async def accept(self):
            pass

        async def receive_json(self):
            return {"token": "controlled-test-token"}

        async def receive(self):
            return {"type": "websocket.disconnect"}

    monkeypatch.setattr(main, "authorized", lambda value: None)
    monkeypatch.setattr(main, "events", lambda *args: [])

    async def scenario():
        await asyncio.wait_for(main.stream(Socket(), "run"), timeout=0.5)

    asyncio.run(scenario())


def test_terminal_status_closes_stream_normally(monkeypatch):
    class Socket:
        headers = {"origin": "http://127.0.0.1:8101"}
        closed = None
        sent = None

        async def accept(self):
            pass

        async def receive_json(self):
            return {"token": "controlled-test-token"}

        async def send_json(self, payload):
            self.sent = payload

        async def close(self, code):
            self.closed = code

    monkeypatch.setattr(main, "authorized", lambda value: None)
    monkeypatch.setattr(
        main,
        "events",
        lambda *args: [{"id": 1, "kind": "status", "payload": {"status": "completed"}}],
    )
    socket = Socket()
    asyncio.run(main.stream(socket, "run"))
    assert socket.closed == 1000
    assert socket.sent[0]["payload"]["status"] == "completed"
