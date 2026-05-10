"""End-to-end API flow against real PostgreSQL (requires migrated schema + seeds)."""

from __future__ import annotations

import uuid

import pytest

WINE_PAYLOAD = {
    "fixed_acidity": 7.4,
    "volatile_acidity": 0.7,
    "citric_acid": 0.0,
    "residual_sugar": 1.9,
    "chlorides": 0.076,
    "free_sulfur_dioxide": 11.0,
    "total_sulfur_dioxide": 34.0,
    "density": 0.9978,
    "ph": 3.51,
    "sulphates": 0.56,
    "alcohol": 9.4,
}


@pytest.mark.integration
def test_register_predict_and_charge(client, pg_engine) -> None:
    email = f"it_{uuid.uuid4().hex[:10]}@example.com"
    password = "integration-test-pass-123"

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password},
    )
    assert reg.status_code == 200, reg.text
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    balance_before = me.json()["balance_credits"]

    job = client.post("/api/v1/predictions", json=WINE_PAYLOAD, headers=headers)
    assert job.status_code == 202, job.text
    body = job.json()
    job_id = body["job_id"]

    status_resp = client.get(f"/api/v1/predictions/{job_id}", headers=headers)
    assert status_resp.status_code == 200
    data = status_resp.json()
    assert data["status"] == "succeeded"
    assert data["predicted_quality"] is not None
    assert data["credits_charged"] is not None

    me2 = client.get("/api/v1/users/me", headers=headers)
    assert me2.status_code == 200
    assert me2.json()["balance_credits"] == balance_before - data["credits_charged"]


@pytest.mark.integration
def test_register_conflict_same_email(client, pg_engine) -> None:
    email = f"dup_{uuid.uuid4().hex[:10]}@example.com"
    password = "integration-test-pass-123"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": password}).status_code == 200
    dup = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert dup.status_code == 409


@pytest.mark.integration
def test_prediction_idempotency_returns_same_job(client, pg_engine) -> None:
    email = f"idemp_{uuid.uuid4().hex[:10]}@example.com"
    password = "integration-test-pass-123"
    reg = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    key = "idem-key-123"

    first = client.post(
        "/api/v1/predictions",
        json=WINE_PAYLOAD,
        headers={**headers, "Idempotency-Key": key},
    )
    second = client.post(
        "/api/v1/predictions",
        json=WINE_PAYLOAD,
        headers={**headers, "Idempotency-Key": key},
    )
    assert first.status_code == 202
    assert second.status_code == 202
    assert first.json()["job_id"] == second.json()["job_id"]
