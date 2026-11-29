import pytest

import app as app_module


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "run_pipeline", lambda message, history=None: {
        "answer": f"echo: {message}", "sources": ["Water & Drainage Guide"], "intent": "water",
        "is_action": False, "confidence": 70, "ok": True})
    app_module.limiter.hits.clear()
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_home_page(client):
    r = client.get("/")
    assert r.status_code == 200 and b"Civic" in r.data
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert "Content-Security-Policy" in r.headers


def test_chat_success_contract(client):
    r = client.post("/get", json={"message": "water leak", "history": []})
    assert r.status_code == 200
    body = r.get_json()
    assert set(body) >= {"response", "sources", "intent", "is_action", "confidence", "ok", "latency_ms"}
    assert body["response"] == "echo: water leak"


@pytest.mark.parametrize("payload", [
    None, {}, {"message": ""}, {"message": "   "}, {"message": 123},
    {"message": "x" * 1001}, {"message": "hi", "history": "not a list"},
])
def test_chat_rejects_bad_input(client, payload):
    r = client.post("/get", json=payload) if payload is not None else client.post("/get", data="nope")
    assert r.status_code == 400 and "error" in r.get_json()


def test_history_is_sanitised(client, monkeypatch):
    seen = {}

    def capture(message, history=None):
        seen["history"] = history
        return {"answer": "a", "sources": [], "intent": "general",
                "is_action": False, "confidence": 0, "ok": True}

    monkeypatch.setattr(app_module, "run_pipeline", capture)
    hist = [{"role": "system", "content": "evil"}, {"role": "user", "content": "y" * 5000}, 7]
    client.post("/get", json={"message": "hi", "history": hist})
    assert seen["history"] == [{"role": "user", "content": "y" * 2000}]


def test_llm_down_returns_503(client, monkeypatch):
    monkeypatch.setattr(app_module, "run_pipeline", lambda message, history=None: {
        "answer": "down", "sources": [], "intent": "water", "is_action": False,
        "confidence": None, "ok": False})
    assert client.post("/get", json={"message": "water"}).status_code == 503


def test_pipeline_crash_returns_500(client, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("x")
    monkeypatch.setattr(app_module, "run_pipeline", boom)
    r = client.post("/get", json={"message": "water"})
    assert r.status_code == 500 and "error" in r.get_json()


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(app_module, "limiter", app_module.RateLimiter(3))
    codes = [client.post("/get", json={"message": "hi"}).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[3:] == [429, 429]


def test_body_too_large(client):
    r = client.post("/get", data="x" * (70 * 1024), content_type="application/json")
    assert r.status_code == 413


def test_unknown_route_and_method(client):
    assert client.get("/nope").status_code == 404
    assert client.get("/get").status_code == 405
