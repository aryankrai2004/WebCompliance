from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.permissions import require_authenticated_user
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.database.database import get_db
from app.database.models import AuditLog, RevokedToken, User
from app.schemas.auth import (
    AuthLoginRequest,
    AuthRegisterRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_user_response(u: User) -> UserResponse:
    return UserResponse(
        id=u.id,
        username=u.username,
        email=u.email,
        full_name=u.full_name,
        role=u.role,
        is_active=u.is_active,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: AuthRegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    if db.query(User).filter(User.username == payload.username).first():
        raise ConflictError("Username is already registered.")
    if db.query(User).filter(User.email == payload.email).first():
        raise ConflictError("Email is already registered.")

    # First local user receives admin role; subsequent users default to auditor
    is_first = db.query(User).count() == 0
    user = User(
        username=payload.username.strip(),
        email=payload.email.strip().lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="admin" if is_first else "auditor",
    )
    db.add(user)
    db.add(
        AuditLog(
            actor=user.username,
            action="USER_REGISTERED",
            resource_type="user",
            resource_id=user.id,
            detail=f"Registered local user {user.username}",
        )
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role)
    return TokenResponse(access_token=token, user=_to_user_response(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: AuthLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid username or password.")
    if not user.is_active:
        raise AuthenticationError("User account is inactive.")

    db.add(
        AuditLog(
            actor=user.username,
            action="USER_LOGIN",
            resource_type="user",
            resource_id=user.id,
            detail="Local JWT login succeeded",
        )
    )
    db.commit()
    token = create_access_token(subject=user.id, role=user.role)
    return TokenResponse(access_token=token, user=_to_user_response(user))


@router.post("/logout")
def logout(
    authorization: str | None = Header(default=None),
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if authorization and " " in authorization:
        token = authorization.split(" ", 1)[1].strip()
        try:
            payload = decode_access_token(token)
            jti = payload.get("jti")
            exp_ts = payload.get("exp")
            if jti and not db.query(RevokedToken).filter(RevokedToken.jti == str(jti)).first():
                exp_dt = (
                    datetime.fromtimestamp(int(exp_ts), tz=timezone.utc)
                    if exp_ts
                    else None
                )
                db.add(RevokedToken(jti=str(jti), user_id=user.id, expires_at=exp_dt))
        except AuthenticationError:
            pass
    db.add(
        AuditLog(
            actor=user.username,
            action="USER_LOGOUT",
            resource_type="user",
            resource_id=user.id,
            detail="User logged out and JWT revoked",
        )
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(require_authenticated_user)) -> UserResponse:
    return _to_user_response(user)
