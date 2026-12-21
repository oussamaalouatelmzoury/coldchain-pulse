from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import settings
from app.services.auth import create_token, decode_token, hash_password, verify_password


def test_password_hash_and_verify():
    stored = hash_password("correct horse")
    assert stored != "correct horse"
    assert verify_password(stored, "correct horse")
    assert not verify_password(stored, "wrong")


def test_unknown_user_never_verifies():
    assert not verify_password(None, "timing-equaliser")


def test_token_round_trip():
    token, _ = create_token("op@example.com", "operator")
    claims = decode_token(token)
    assert claims is not None
    assert claims["sub"] == "op@example.com"
    assert claims["role"] == "operator"


def test_expired_token_is_rejected():
    long_ago = datetime.now(UTC) - timedelta(minutes=settings.token_ttl_minutes + 1)
    token, _ = create_token("op@example.com", "operator", now=long_ago)
    assert decode_token(token) is None


def test_tampered_or_foreign_tokens_are_rejected():
    token, _ = create_token("op@example.com", "viewer")
    assert decode_token(token[:-2] + "xx") is None

    forged = jwt.encode(
        {"sub": "x", "role": "operator", "exp": datetime.now(UTC) + timedelta(hours=1)},
        "another-secret",
        algorithm="HS256",
    )
    assert decode_token(forged) is None


def test_unknown_role_is_rejected():
    token = jwt.encode(
        {"sub": "x", "role": "admin", "exp": datetime.now(UTC) + timedelta(hours=1)},
        settings.jwt_secret,
        algorithm="HS256",
    )
    assert decode_token(token) is None
