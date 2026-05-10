"""Admin API (requires PostgreSQL + migrated schema with loyalty seeds)."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text


def _promote_admin(pg_engine, email: str) -> None:
    with pg_engine.begin() as conn:
        conn.execute(
            text("UPDATE users SET role = 'admin' WHERE email = :email"),
            {"email": email.strip().lower()},
        )


@pytest.mark.integration
def test_admin_loyalty_tiers_and_forbidden_for_user(client, pg_engine) -> None:
    user_email = f"u_{uuid.uuid4().hex[:10]}@example.com"
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": user_email, "password": "password-ok-12345"},
    )
    assert reg.status_code == 200
    user_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    blocked = client.get("/api/v1/admin/loyalty-tiers", headers=user_headers)
    assert blocked.status_code == 403

    admin_email = f"adm_{uuid.uuid4().hex[:10]}@example.com"
    admin_reg = client.post(
        "/api/v1/auth/register",
        json={"email": admin_email, "password": "password-ok-12345"},
    )
    assert admin_reg.status_code == 200
    _promote_admin(pg_engine, admin_email)
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": admin_email, "password": "password-ok-12345"},
    ).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    tiers = client.get("/api/v1/admin/loyalty-tiers", headers=admin_headers)
    assert tiers.status_code == 200
    body = tiers.json()
    assert len(body) >= 3
    codes = {t["code"] for t in body}
    assert "bronze" in codes and "silver" in codes and "gold" in codes

    bronze = next(t for t in body if t["code"] == "bronze")
    tid = bronze["id"]
    patch = client.patch(
        f"/api/v1/admin/loyalty-tiers/{tid}",
        headers=admin_headers,
        json={"discount_percent": 3},
    )
    assert patch.status_code == 200, patch.text
    assert patch.json()["discount_percent"] == 3

    users = client.get("/api/v1/admin/users", headers=admin_headers, params={"limit": 20})
    assert users.status_code == 200
    rows = users.json()
    assert any(r["email"] == user_email for r in rows)
    urow = next(r for r in rows if r["email"] == user_email)
    assert urow["discount_percent_cached"] == 3
    assert urow["balance_credits"] >= 0

    price_get = client.get("/api/v1/admin/billing/base-prediction-price", headers=admin_headers)
    assert price_get.status_code == 200
    assert price_get.json()["value_int"] >= 1
    price_patch = client.patch(
        "/api/v1/admin/billing/base-prediction-price",
        headers=admin_headers,
        json={"value_int": 12},
    )
    assert price_patch.status_code == 200, price_patch.text
    assert price_patch.json()["value_int"] == 12


@pytest.mark.integration
def test_admin_recalculate_loyalty(client, pg_engine) -> None:
    admin_email = f"rc_{uuid.uuid4().hex[:10]}@example.com"
    assert client.post(
        "/api/v1/auth/register",
        json={"email": admin_email, "password": "password-ok-12345"},
    ).status_code == 200
    _promote_admin(pg_engine, admin_email)
    admin_token = client.post(
        "/api/v1/auth/login",
        json={"email": admin_email, "password": "password-ok-12345"},
    ).json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    r = client.post("/api/v1/admin/loyalty/recalculate", headers=admin_headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert "users_updated" in data
    assert data["users_updated"] >= 1
    assert "activity_month" in data
