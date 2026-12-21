from __future__ import annotations

import hashlib
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings
from app.core.exceptions import AppBaseException, AuthenticationError

_password_hasher = PasswordHasher()
# Precomputed dummy hash used to keep verification timing constant for unknown accounts
_DUMMY_ARGON2_HASH = _password_hasher.hash("DummyConstantTimingCheck!2026")

_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
_USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_.-]{3,64}$")
_COMMON_WEAK_PASSWORDS = {
    "password",
    "password123",
    "12345678",
    "123456789",
    "1234567890",
    "qwerty123",
    "admin123",
    "welcome123",
    "letmein123",
    "changeme123",
}


def hash_password(plain_password: str) -> str:
    """Hash a password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2 hash."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, Exception):
        return False


def verify_dummy_password(plain_password: str) -> None:
    """Perform a constant-cost Argon2 verify to mitigate timing-based user enumeration."""
    verify_password(plain_password, _DUMMY_ARGON2_HASH)


def validate_email_format(email: str) -> str:
    cleaned = email.strip().lower()
    if len(cleaned) < 5 or len(cleaned) > 255 or not _EMAIL_REGEX.match(cleaned):
        raise AppBaseException(
            message="Please enter a valid email address.",
            code="VALIDATION_ERROR",
            status_code=422,
            details={"field": "email"},
        )
    return cleaned


def validate_username_format(username: str) -> str:
    cleaned = username.strip()
    if not _USERNAME_REGEX.match(cleaned):
        raise AppBaseException(
            message="Username must be 3-64 characters using letters, numbers, '.', '_', or '-'.",
            code="VALIDATION_ERROR",
            status_code=422,
            details={"field": "username"},
        )
    return cleaned


def validate_password_strength(password: str, field_name: str = "password") -> str:
    errors: list[str] = []
    if len(password) < 10:
        errors.append("at least 10 characters")
    if len(password) > 128:
        errors.append("at most 128 characters")
    if not re.search(r"[A-Z]", password):
        errors.append("one uppercase letter")
    if not re.search(r"[a-z]", password):
        errors.append("one lowercase letter")
    if not re.search(r"\d", password):
        errors.append("one digit")
    if not re.search(r"[^A-Za-z0-9\s]", password):
        errors.append("one special character")
    if password.strip() != password:
        errors.append("no leading or trailing spaces")
    if password.lower() in _COMMON_WEAK_PASSWORDS:
        errors.append("not a commonly guessed password")

    if errors:
        raise AppBaseException(
            message=f"Password must contain {', '.join(errors)}.",
            code="WEAK_PASSWORD",
            status_code=422,
            details={"field": field_name, "requirements": errors},
        )
    return password


def generate_opaque_token(num_bytes: int = 36) -> str:
    """Generate a cryptographically random URL-safe token."""
    return secrets.token_urlsafe(num_bytes)


def hash_token(raw_token: str) -> str:
    """Compute SHA-256 hex digest so raw session/refresh/verification secrets are never stored."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(
    subject: str,
    role: str = "auditor",
    session_id: Optional[str] = None,
    jti: Optional[str] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed local JWT access token bound to a user session when provided."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "jti": jti or uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if session_id:
        payload["sid"] = session_id
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a local JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return dict(payload)
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid or expired authentication token.") from exc
