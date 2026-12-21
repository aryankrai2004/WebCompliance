from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Body, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.permissions import (
    REFRESH_COOKIE_NAME,
    require_authenticated_user,
    verify_csrf_if_cookie_auth,
)
from app.database.database import get_db
from app.database.models import User
from app.schemas.auth import (
    AuthLoginRequest,
    AuthRegisterRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserResponse,
    UserSessionsListResponse,
    VerifyEmailRequest,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication & Sessions"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: AuthRegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    token_resp, raw_refresh, csrf_token = auth_service.register_user(db, payload, request=request)
    auth_service.set_auth_cookies(
        response,
        access_token=token_resp.access_token,
        refresh_token=raw_refresh,
        csrf_token=csrf_token,
        request=request,
    )
    return token_resp


@router.post("/login", response_model=TokenResponse)
def login(
    payload: AuthLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    token_resp, raw_refresh, csrf_token = auth_service.authenticate_user(db, payload, request=request)
    auth_service.set_auth_cookies(
        response,
        access_token=token_resp.access_token,
        refresh_token=raw_refresh,
        csrf_token=csrf_token,
        request=request,
    )
    return token_resp


@router.post("/refresh", response_model=TokenResponse)
def refresh_session(
    request: Request,
    response: Response,
    payload: Optional[RefreshTokenRequest] = Body(default=None),
    db: Session = Depends(get_db),
) -> TokenResponse:
    cookie_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    body_refresh = payload.refresh_token if payload else None
    used_cookie = bool(cookie_refresh and not body_refresh)
    if used_cookie:
        verify_csrf_if_cookie_auth(request, used_cookie_auth=True)

    raw_refresh = body_refresh or cookie_refresh
    token_resp, new_refresh, new_csrf = auth_service.refresh_user_session(
        db, raw_refresh, request=request
    )
    auth_service.set_auth_cookies(
        response,
        access_token=token_resp.access_token,
        refresh_token=new_refresh,
        csrf_token=new_csrf,
        request=request,
    )
    return token_resp


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    session_id = getattr(request.state, "session_id", None)
    access_jti = getattr(request.state, "access_jti", None)
    result = auth_service.logout_current_session(
        db, user, session_id=session_id, access_jti=access_jti
    )
    auth_service.clear_auth_cookies(response)
    return result


@router.get("/me", response_model=UserResponse)
def me(
    request: Request,
    user: User = Depends(require_authenticated_user),
) -> UserResponse:
    session_id = getattr(request.state, "session_id", None)
    return auth_service.to_user_response(user, session_id=session_id)


@router.post("/verify-email", response_model=UserResponse)
def verify_email(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
) -> UserResponse:
    return auth_service.verify_user_email(db, payload.token)


@router.post("/resend-verification")
def resend_verification(
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> dict[str, Optional[str]]:
    return auth_service.resend_verification(db, user)


@router.get("/sessions", response_model=UserSessionsListResponse)
def list_sessions(
    request: Request,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> UserSessionsListResponse:
    current_sid = getattr(request.state, "session_id", None)
    return auth_service.list_user_sessions(db, user, current_session_id=current_sid)


@router.delete("/sessions/others")
def revoke_other_sessions(
    request: Request,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    current_sid = getattr(request.state, "session_id", None)
    return auth_service.revoke_other_sessions(db, user, current_session_id=current_sid)


@router.delete("/sessions/{session_id}")
def revoke_session(
    session_id: str,
    request: Request,
    response: Response,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    current_sid = getattr(request.state, "session_id", None)
    res = auth_service.revoke_session_by_id(db, user, session_id)
    if current_sid and current_sid == session_id:
        auth_service.clear_auth_cookies(response)
    return res
