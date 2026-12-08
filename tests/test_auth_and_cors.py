"""State-changing endpoints require the operator key when one is configured; CORS is closed by default."""
import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_open_in_development_mode_when_no_key_is_set(monkeypatch):
    monkeypatch.delenv("RESQ_OPERATOR_KEY", raising=False)
    assert client.post("/api/incidents", json={}).status_code != 401


def test_post_without_key_is_rejected_when_configured(monkeypatch):
    monkeypatch.setenv("RESQ_OPERATOR_KEY", "k3y")
    assert client.post("/api/incidents", json={}).status_code == 401
    assert client.post("/api/incidents", json={}, headers={"X-Operator-Key": "wrong"}).status_code == 401


def test_post_with_key_passes_the_gate(monkeypatch):
    monkeypatch.setenv("RESQ_OPERATOR_KEY", "k3y")
    assert client.post("/api/incidents", json={}, headers={"X-Operator-Key": "k3y"}).status_code != 401


@pytest.mark.parametrize("path", ["/api/health", "/api/incidents"])
def test_reads_stay_open(monkeypatch, path):
    monkeypatch.setenv("RESQ_OPERATOR_KEY", "k3y")
    assert client.get(path).status_code == 200


def test_every_dispatch_authorising_route_is_gated(monkeypatch):
    monkeypatch.setenv("RESQ_OPERATOR_KEY", "k3y")
    routes = [r for r in app.routes if hasattr(r, "methods") and "POST" in r.methods and r.path.startswith("/api")]
    assert routes, "expected POST routes"
    for r in routes:
        path = r.path.replace("{incident_id}", "X").replace("{action_id}", "Y").replace("{scenario_id}", "Z")
        path = path.replace("{", "x").replace("}", "")
        assert client.post(path, json={}).status_code == 401, r.path


def test_cors_is_not_open_by_default():
    r = client.get("/api/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in r.headers
