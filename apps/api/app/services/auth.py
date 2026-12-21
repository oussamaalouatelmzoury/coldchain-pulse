"""Password hashing (Argon2id) and signed, stateless session tokens (JWT, HS256)."""

from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import settings

ALGORITHM = "HS256"
ROLES = ("operator", "viewer")

_hasher = PasswordHasher()
_DUMMY_HASH = _hasher.hash("timing-equaliser")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(stored_hash: str | None, password: str) -> bool:
    """Same work whether the user exists or not, so timing reveals nothing."""
    try:
        _hasher.verify(stored_hash or _DUMMY_HASH, password)
        return stored_hash is not None
    except (VerifyMismatchError, InvalidHashError):
        return False


def create_token(email: str, role: str, now: datetime | None = None) -> tuple[str, datetime]:
    now = now or datetime.now(UTC)
    expires = now + timedelta(minutes=settings.token_ttl_minutes)
    token = jwt.encode(
        {"sub": email, "role": role, "iat": now, "exp": expires},
        settings.jwt_secret,
        algorithm=ALGORITHM,
    )
    return token, expires


def decode_token(token: str) -> dict | None:
    """Claims of a valid, unexpired token with a known role; None otherwise."""
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub", "role"]},
        )
    except jwt.PyJWTError:
        return None
    return claims if claims.get("role") in ROLES else None
