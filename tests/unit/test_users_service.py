"""Unit tests for ``app.services.users`` with mocked SQLAlchemy session."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models.user import User
from app.services import users as users_service


def _queue_scalars_first(*values):
    """Each ``db.scalars()`` returns ``.first()`` → next value in ``values``."""

    def _one_first(val):
        m = MagicMock()
        m.first.return_value = val
        return m

    q = [_one_first(v) for v in values]

    def side_effect(*_a, **_kw):
        return q.pop(0)

    return side_effect


def test_register_user_conflict_when_email_exists() -> None:
    db = MagicMock(spec=Session)
    existing = MagicMock(spec=User)
    db.scalars.side_effect = _queue_scalars_first(existing)

    with pytest.raises(HTTPException) as ei:
        users_service.register_user(db, email="a@example.com", password="password123")

    assert ei.value.status_code == 409
    db.commit.assert_not_called()


def test_register_user_success_with_bronze_tier() -> None:
    bronze = MagicMock()
    bronze.id = 1
    bronze.discount_percent = 0

    db = MagicMock(spec=Session)
    db.scalars.side_effect = _queue_scalars_first(None, bronze)

    user = users_service.register_user(db, email=" New@Example.com ", password="password123")

    assert user.email == "new@example.com"
    db.add.assert_called()
    db.flush.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(user)


def test_register_user_integrity_error_maps_to_409() -> None:
    bronze = MagicMock(id=1, discount_percent=0)
    db = MagicMock(spec=Session)
    db.scalars.side_effect = _queue_scalars_first(None, bronze)
    db.commit.side_effect = IntegrityError("stmt", {}, orig=Exception())

    with pytest.raises(HTTPException) as ei:
        users_service.register_user(db, email="x@example.com", password="password123")

    assert ei.value.status_code == 409
    db.rollback.assert_called_once()


def test_register_user_without_bronze_seed_still_commits() -> None:
    db = MagicMock(spec=Session)
    db.scalars.side_effect = _queue_scalars_first(None, None)

    users_service.register_user(db, email="solo@example.com", password="password123")

    db.commit.assert_called_once()


def test_authenticate_user_success() -> None:
    pwd = "correct horse battery staple"
    u = MagicMock(spec=User)
    u.password_hash = hash_password(pwd)
    u.is_active = True

    db = MagicMock(spec=Session)
    db.scalars.return_value.first.return_value = u

    out = users_service.authenticate_user(db, email=" u@example.com ", password=pwd)
    assert out is u


def test_authenticate_user_wrong_password() -> None:
    u = MagicMock(spec=User)
    u.password_hash = hash_password("secret")

    db = MagicMock(spec=Session)
    db.scalars.return_value.first.return_value = u

    with pytest.raises(HTTPException) as ei:
        users_service.authenticate_user(db, email="u@example.com", password="wrong")

    assert ei.value.status_code == 401


def test_authenticate_user_unknown_email() -> None:
    db = MagicMock(spec=Session)
    db.scalars.return_value.first.return_value = None

    with pytest.raises(HTTPException) as ei:
        users_service.authenticate_user(db, email="missing@example.com", password="x")

    assert ei.value.status_code == 401


def test_authenticate_user_inactive() -> None:
    u = MagicMock(spec=User)
    u.password_hash = hash_password("ok")
    u.is_active = False
    db = MagicMock(spec=Session)
    db.scalars.return_value.first.return_value = u

    with pytest.raises(HTTPException) as ei:
        users_service.authenticate_user(db, email="u@example.com", password="ok")

    assert ei.value.status_code == 401


def test_authenticate_user_none_password_verify_branch() -> None:
    """Covers ``verify_password`` failure when user exists."""
    u = MagicMock(spec=User)
    u.password_hash = "not-a-valid-bcrypt-string"
    db = MagicMock(spec=Session)
    db.scalars.return_value.first.return_value = u

    with pytest.raises(HTTPException):
        users_service.authenticate_user(db, email="u@example.com", password="whatever")
