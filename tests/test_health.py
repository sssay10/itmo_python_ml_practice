"""Smoke tests that do not require external services."""

from fastapi.testclient import TestClient


def test_health_ok() -> None:
    from app.main import app

    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
