"""Pydantic schema validation."""

import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginRequest, RegisterRequest


def test_register_password_too_short() -> None:
    with pytest.raises(ValidationError):
        RegisterRequest(email="a@b.co", password="short")


def test_register_ok() -> None:
    r = RegisterRequest(email="user@example.com", password="longenough")
    assert r.email == "user@example.com"


def test_login_accepts_short_password_field() -> None:
    """Login schema allows any non-empty password string."""
    LoginRequest(email="u@e.com", password="x")
