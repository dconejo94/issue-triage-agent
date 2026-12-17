import pytest
from fastapi.testclient import TestClient

from app.config import get_settings


@pytest.fixture
def client(model_dir, monkeypatch):
    monkeypatch.setenv("MODEL_DIR", str(model_dir))
    monkeypatch.setenv("GIT_SHA", "abc123")
    get_settings.cache_clear()
    from app.main import app

    with TestClient(app) as c:
        yield c
    get_settings.cache_clear()


def test_health_ready_version(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json()["status"] == "ready"
    assert client.get("/version").json()["version"] == "abc123"


def test_triage_returns_labels(client):
    r = client.post("/triage", json={"title": "kubelet crashes on startup", "body": "panic"})
    assert r.status_code == 200
    body = r.json()
    assert body["type"] == "bug"
    assert body["priority"] in {"high", "medium", "low"}
    assert body["source"] == "baseline"


def test_triage_validates_input(client):
    assert client.post("/triage", json={"title": ""}).status_code == 422


def test_metrics_exposed(client):
    client.post("/triage", json={"title": "typo in the README"})
    assert "triage_requests_total" in client.get("/metrics").text


def test_not_ready_without_model(tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_DIR", str(tmp_path / "missing"))
    get_settings.cache_clear()
    from app.main import app

    with TestClient(app) as c:
        assert c.get("/health").status_code == 200
        assert c.get("/ready").status_code == 503
    get_settings.cache_clear()
