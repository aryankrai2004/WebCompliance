from __future__ import annotations

from typing import Optional

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import decode_access_token
from app.database.database import get_db
from app.database.models import RevokedToken, User


def get_optional_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Resolve authenticated user when Bearer token is provided; enforces when auth_required=True."""
    settings = get_settings()

    if not authorization:
        if settings.auth_required:
            raise AuthenticationError("Missing Authorization Bearer token.")
        return None

    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthenticationError("Authorization header must use Bearer scheme.")

    payload = decode_access_token(parts[1].strip())
    jti = payload.get("jti")
    if jti and db.query(RevokedToken).filter(RevokedToken.jti == str(jti)).first():
        raise AuthenticationError("Authentication token has been revoked.")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Token missing subject claim.")

    user = db.query(User).filter(User.id == str(user_id), User.is_active.is_(True)).first()
    if not user:
        raise AuthenticationError("User account not found or inactive.")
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
