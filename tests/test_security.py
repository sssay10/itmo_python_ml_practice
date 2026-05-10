"""Unit tests for password hashing and JWT helpers."""

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip() -> None:
    digest = hash_password("correct horse battery staple")
    assert verify_password("correct horse battery staple", digest)
    assert not verify_password("wrong", digest)


def test_jwt_roundtrip() -> None:
    sub = "550e8400-e29b-41d4-a716-446655440000"
    token = create_access_token(subject=sub)
    payload = decode_access_token(token)
    assert payload["sub"] == sub
