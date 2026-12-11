"""Password hashing and JWT authentication utilities."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from functools import lru_cache

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError
from pwdlib.hashers.bcrypt import BcryptHasher

from app.core.config import Settings, get_settings

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72

_password_hasher = PasswordHash((BcryptHasher(rounds=12),))


class UserRole(str, Enum):
    """Supported authenticated user roles enforced by RBAC."""

    ADMIN = "ADMIN"
    MERCHANT = "MERCHANT"
    USER = "USER"


class TokenValidationError(Exception):
    """Raised when an access token is missing required claims, invalid, or expired."""


@dataclass(frozen=True, slots=True)
class TokenPayload:
    """Verified server-side claims extracted from a signed JWT access token."""

    user_id: int
    role: UserRole
    expires_at: datetime


def validate_password_strength(password: str) -> str:
    """Validate password length and bcrypt byte-length constraints."""
    if not password or not password.strip():
        raise ValueError("Password cannot be empty or whitespace only.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(
            f"Password must not exceed {MAX_PASSWORD_BYTES} UTF-8 bytes."
        )
    return password


def hash_password(password: str) -> str:
    """Hash a validated plaintext password using bcrypt."""
    validate_password_strength(password)
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored password hash."""
    if not plain_password or not password_hash:
        return False
    if len(plain_password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        return False
    try:
        return _password_hasher.verify(plain_password, password_hash)
    except (UnknownHashError, ValueError):
        return False


@lru_cache
def _get_dummy_bcrypt_hash() -> str:
    return _password_hasher.hash("timing-protection-placeholder")


def dummy_verify_password(plain_password: str) -> None:
    """Run a constant-work verification when an account lookup misses."""
    verify_password(plain_password, _get_dummy_bcrypt_hash())


def create_access_token(
    *,
    user_id: int,
    role: UserRole,
    expires_delta: timedelta | None = None,
    settings: Settings | None = None,
) -> tuple[str, int]:
    """Generate a signed JWT access token and return (token, expires_in_seconds)."""
    active_settings = settings or get_settings()
    lifetime = expires_delta or timedelta(
        minutes=active_settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    now = datetime.now(timezone.utc)
    expire_at = now + lifetime

    payload = {
        "sub": str(user_id),
        "role": role.value,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire_at.timestamp()),
    }
    encoded_jwt = jwt.encode(
        payload,
        active_settings.JWT_SECRET_KEY,
        algorithm=active_settings.JWT_ALGORITHM,
    )
    return encoded_jwt, max(0, int(lifetime.total_seconds()))


def decode_access_token(
    token: str,
    *,
    settings: Settings | None = None,
) -> TokenPayload:
    """Validate JWT signature, expiration, and required claims."""
    if not token or not token.strip():
        raise TokenValidationError("Access token is empty.")

    active_settings = settings or get_settings()
    try:
        payload = jwt.decode(
            token,
            active_settings.JWT_SECRET_KEY,
            algorithms=[active_settings.JWT_ALGORITHM],
            options={"require": ["sub", "role", "exp", "iat", "type"]},
        )
    except InvalidTokenError as exc:
        raise TokenValidationError("Invalid or expired authentication token.") from exc

    if payload.get("type") != "access":
        raise TokenValidationError("Invalid token type.")

    try:
        user_id = int(payload["sub"])
        if user_id <= 0:
            raise ValueError("User ID must be positive.")
        role = UserRole(payload["role"])
        expires_at = datetime.fromtimestamp(int(payload["exp"]), tz=timezone.utc)
    except (KeyError, TypeError, ValueError) as exc:
        raise TokenValidationError("Malformed authentication token claims.") from exc

    return TokenPayload(user_id=user_id, role=role, expires_at=expires_at)
