from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, NotFoundError, PermissionDeniedError
from app.core.security import decode_access_token
from app.database.database import get_db
from app.database.models import RevokedToken, User, UserSession

ACCESS_COOKIE_NAME = "wc_access_token"
REFRESH_COOKIE_NAME = "wc_refresh_token"
CSRF_COOKIE_NAME = "wc_csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"
_STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def verify_csrf_if_cookie_auth(request: Request, used_cookie_auth: bool) -> None:
    """Enforce double-submit CSRF validation on state-changing cookie-authenticated requests."""
    if not used_cookie_auth:
        return
    if request.method.upper() not in _STATE_CHANGING_METHODS:
        return
    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME, "")
    csrf_header = request.headers.get(CSRF_HEADER_NAME, "")
    if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
        raise PermissionDeniedError("Invalid or missing CSRF token.")


def get_optional_current_user(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Resolve authenticated user via Bearer token or HttpOnly cookie; enforces when auth_required=True."""
    settings = get_settings()
    request.state.session_id = None
    request.state.access_jti = None
    request.state.auth_source = None

    token: Optional[str] = None
    used_cookie_auth = False

    if authorization:
        parts = authorization.split(" ", 1)
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise AuthenticationError("Authorization header must use Bearer scheme.")
        token = parts[1].strip()
    elif ACCESS_COOKIE_NAME in request.cookies:
        token = request.cookies.get(ACCESS_COOKIE_NAME, "").strip() or None
        used_cookie_auth = token is not None

    if not token:
        if settings.auth_required:
            raise AuthenticationError("Authentication required.")
        return None

    verify_csrf_if_cookie_auth(request, used_cookie_auth)

    payload = decode_access_token(token)
    jti = payload.get("jti")
    if jti and db.query(RevokedToken).filter(RevokedToken.jti == str(jti)).first():
        raise AuthenticationError("Authentication token has been revoked.")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Token missing subject claim.")

    now = datetime.now(timezone.utc)
    sid = payload.get("sid")
    if sid:
        session = db.query(UserSession).filter(UserSession.id == str(sid)).first()
        if (
            not session
            or session.user_id != str(user_id)
            or not session.is_active
            or session.revoked_at is not None
            or _ensure_utc(session.expires_at) <= now
            or (jti and session.access_jti != str(jti))
        ):
            raise AuthenticationError("Session is expired or has been revoked.")

        # Update session activity timestamp cleanly (throttled to reduce write churn)
        last_act = _ensure_utc(session.last_activity_at)
        if (now - last_act).total_seconds() >= 60:
            session.last_activity_at = now
            db.commit()

    user = db.query(User).filter(User.id == str(user_id), User.is_active.is_(True)).first()
    if not user:
        raise AuthenticationError("User account not found or inactive.")

    request.state.session_id = str(sid) if sid else None
    request.state.access_jti = str(jti) if jti else None
    request.state.auth_source = "cookie" if used_cookie_auth else "bearer"
    return user


def require_authenticated_user(
    user: Optional[User] = Depends(get_optional_current_user),
) -> User:
    """Strictly require an authenticated active user regardless of global auth_required flag."""
    if user is None:
        raise AuthenticationError("Authentication required for this endpoint.")
    return user


def require_admin_role(
    user: User = Depends(require_authenticated_user),
) -> User:
    if user.role != "admin":
        raise PermissionDeniedError("Admin privileges required.")
    return user


def owner_filter(model: type, user: Optional[User], *, owner_col: str = "user_id") -> list:
    """Return SQLAlchemy filter clauses enforcing strict per-user ownership and excluding unassigned legacy rows."""
    clauses = []
    if hasattr(model, "is_legacy_unassigned"):
        clauses.append(getattr(model, "is_legacy_unassigned").is_(False))
    col = getattr(model, owner_col)
    if user is not None:
        clauses.append(col == user.id)
    else:
        clauses.append(col.is_(None))
    return clauses


def assert_resource_owner(
    row: object | None,
    user: Optional[User],
    resource_name: str,
    identifier: str,
    *,
    owner_col: str = "user_id",
):
    """Verify row exists, is not legacy-unassigned, and belongs to the current user (404 on mismatch to block IDOR)."""
    if row is None or getattr(row, "is_legacy_unassigned", False):
        raise NotFoundError(resource_name, identifier)
    row_owner = getattr(row, owner_col, None)
    if user is not None:
        if row_owner != user.id:
            raise NotFoundError(resource_name, identifier)
    else:
        if row_owner is not None:
            raise NotFoundError(resource_name, identifier)
    return row
