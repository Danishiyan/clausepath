from fastapi.testclient import TestClient

from src import api

client = TestClient(api.app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_returns_ready_when_no_problems(monkeypatch):
    monkeypatch.setattr(api, "check_ready", lambda: [])
    assert client.get("/ready").json() == {"status": "ready"}


def test_ready_returns_503_with_problems(monkeypatch):
    monkeypatch.setattr(api, "check_ready", lambda: ["model missing"])
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["detail"] == ["model missing"]


def test_version_matches_config():
    assert client.get("/version").json()["version"] == api.CONFIG["project"]["version"]
