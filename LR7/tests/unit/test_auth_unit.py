"""Pure security helpers (no HTTP request / no DB query)."""

import datetime

import jwt
import pytest

from src.auth import create_access_token, hash_password, verify_password
from src.config import settings

pytestmark = pytest.mark.unit


def test_password_hash_is_not_plaintext():
    value = hash_password("my-strong-password")
    assert value != "my-strong-password"
    assert len(value) == 64
    assert verify_password("my-strong-password", value)
    assert not verify_password("wrong-password", value)


def test_same_password_produces_same_digest():
    assert hash_password("hello") == hash_password("hello")
    assert hash_password("hello") != hash_password("HELLO")


def test_jwt_contains_subject_and_expiration():
    token = create_access_token({"sub": "buyer@example.org"})
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    assert payload["sub"] == "buyer@example.org"
    assert "exp" in payload


def test_expired_jwt_rejected():
    token = create_access_token({"sub": "buyer@example.org"}, datetime.timedelta(seconds=-5))
    with pytest.raises(jwt.ExpiredSignatureError):
        jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def test_changed_jwt_signature_rejected():
    token = create_access_token({"sub": "buyer@example.org"})
    header, body, signature = token.split(".")
    bad = f"{header}.{body}.{'A' if signature[-1] != 'A' else 'B'}{signature[:-1]}"
    # Corrupt the signature at its start rather than its last base64 character.
    with pytest.raises(jwt.InvalidTokenError):
        jwt.decode(bad, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
