from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from starlette.websockets import WebSocketDisconnect

from backend.guardrails import PublicDemoGuardrails, RequestBudget


def test_budget_is_atomic_and_expires():
    clock = [0]
    limit = RequestBudget(per_client=3, total=3, window=10, clock=lambda: clock[0])
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: limit.allow("same")[0], range(20)))
    assert sum(results) == 3
    clock[0] = 11
    assert limit.allow("same") == (True, 0)


def test_global_and_extraction_caps_cross_clients():
    limit = RequestBudget(per_client=10, total=3, extraction=1)
    assert limit.allow("a", True)[0]
    assert not limit.allow("b", True)[0]
    assert limit.allow("b")[0] and limit.allow("c")[0]
    assert not limit.allow("d")[0]


def test_cross_site_writes_blocked_but_judges_can_read():
    app = FastAPI()
    app.add_middleware(PublicDemoGuardrails)
    @app.post("/test")
    def write():
        return {"ok": True}
    with TestClient(app) as client:
        for origin in ("https://other.example", "null", "http://["):
            assert client.post("/test", headers={"Origin": origin}).status_code == 403
        result = client.post("/test", headers={"Origin": "http://testserver"})
        assert result.status_code == 200 and result.headers["x-request-id"]
        assert result.headers["x-content-type-options"] == "nosniff"
        assert client.get("/docs").status_code == 200


def test_paid_request_returns_retry_after_when_exhausted(monkeypatch):
    from backend import guardrails
    monkeypatch.setattr(guardrails, "budget", RequestBudget(per_client=1, total=1))
    app = FastAPI()
    app.add_middleware(PublicDemoGuardrails)
    calls = []
    @app.post("/api/feedback/demo")
    def feedback():
        calls.append(True)
        return {"ok": True}
    with TestClient(app) as client:
        assert client.post("/api/feedback/demo").status_code == 200
        blocked = client.post("/api/feedback/demo")
        assert blocked.status_code == 429 and int(blocked.headers["Retry-After"]) > 0
        assert len(calls) == 1


def test_cross_origin_websocket_rejected_before_accept():
    app = FastAPI()
    app.add_middleware(PublicDemoGuardrails)
    with TestClient(app) as client, pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect("/ws/practice", headers={"Origin": "https://other.example"}):
            pass
    assert error.value.code == 1008
