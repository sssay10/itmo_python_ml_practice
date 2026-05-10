"""HTTP 401 paths without database."""

from fastapi.testclient import TestClient


def test_users_me_without_token() -> None:
    from app.main import app

    client = TestClient(app)
    r = client.get("/api/v1/users/me")
    assert r.status_code == 401


def test_predictions_without_token() -> None:
    from app.main import app

    client = TestClient(app)
    r = client.post("/api/v1/predictions", json={})
    assert r.status_code == 401


def test_billing_topup_without_token() -> None:
    from app.main import app

    client = TestClient(app)
    r = client.post("/api/v1/billing/topup", json={"amount_credits": 10})
    assert r.status_code == 401
