import asyncio

import pytest

from backend import engine


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        {"message": {"content": None}},
        {"message": {"content": "Valid"}, "eval_count": -100, "prompt_eval_count": 0},
        {"message": {"content": "Valid"}, "eval_count": 1.5, "prompt_eval_count": 0},
        {"message": {"content": "Valid"}, "eval_count": True, "prompt_eval_count": 0},
    ],
)
def test_invalid_provider_response(monkeypatch, payload):
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return payload

    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            return Response()

    monkeypatch.setattr(engine.httpx, "AsyncClient", Client)
    with pytest.raises(ValueError):
        asyncio.run(engine.model_call("ollama", {"prompt": "Test"}, "Task", "", 128))


def test_provider_contract(monkeypatch):
    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "message": {"content": "Evidence-based output"},
                "eval_count": 10,
                "prompt_eval_count": 20,
            }

    class Client:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, **kwargs):
            assert url.endswith("/api/chat")
            assert kwargs["json"]["stream"] is False
            return Response()

    monkeypatch.setattr(engine.httpx, "AsyncClient", Client)
    assert asyncio.run(engine.model_call("ollama", {"prompt": "Test"}, "Task", "", 128))[1] == 30
