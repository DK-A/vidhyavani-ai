"""FastAPI endpoint tests including sample=1 isolation and rate limiting."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import _RATE_BUCKETS, STORE, app

client = TestClient(app)


def test_health_and_config():
    _RATE_BUCKETS.clear()
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    c = client.get("/api/config")
    assert c.status_code == 200
    data = c.json()
    assert data["mode"] in ("demo", "ai")
    assert len(data["topics"]) >= 1


def test_full_typed_sprint_and_sample_summary():
    _RATE_BUCKETS.clear()
    r_route = client.post("/api/route", json={"utterance": "parallel circuit doubt", "lang": "en"})
    assert r_route.status_code == 200
    assert r_route.json()["topic_id"] == "circuits_parallel"

    start = client.post(
        "/api/session/start",
        json={"device_id": "api-test-dev", "topic_id": "circuits_parallel", "lang": "en"},
    )
    assert start.status_code == 200
    sid = start.json()["session_id"]

    # Sample summary must not mutate DB
    with STORE._conn() as c:
        before = c.execute("SELECT COUNT(*) FROM mastery").fetchone()[0]
    s_sample = client.get("/api/summary?lang=en&device_id=api-test-dev&sample=1")
    assert s_sample.status_code == 200
    assert s_sample.json()["sample"] is True
    assert len(s_sample.json()["parts"]) >= 3
    with STORE._conn() as c:
        after = c.execute("SELECT COUNT(*) FROM mastery").fetchone()[0]
    assert before == after

    # Complete sprint quickly via diagnostic + transfer + wrap
    client.post("/api/turn", json={"session_id": sid, "transcript": "other bulb goes off", "source": "typed"})
    client.post("/api/turn", json={"session_id": sid, "transcript": "separate path", "source": "typed"})
    client.post("/api/turn", json={"session_id": sid, "transcript": "series", "source": "typed"})
    client.post("/api/turn", json={"session_id": sid, "transcript": "parallel", "source": "typed"})
    wrap = client.post(
        "/api/turn",
        json={"session_id": sid, "transcript": "series is one loop and parallel has separate paths so others glow", "source": "typed"},
    )
    assert wrap.status_code == 200
    assert wrap.json()["completed"] is True
