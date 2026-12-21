from __future__ import annotations

import json
import re
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Request, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    AppBaseException,
    AuthenticationError,
    ConflictError,
    NotFoundError,
    RateLimitError,
)
from app.core.permissions import ACCESS_COOKIE_NAME, CSRF_COOKIE_NAME, REFRESH_COOKIE_NAME
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    validate_email_format,
    validate_password_strength,
    validate_username_format,
    verify_dummy_password,
    verify_password,
)
from app.database.models import (
    ApplicabilityAssessment,
    AuditLog,
    DsarTestRecord,
    Evidence,
    Finding,
    ManualEvidence,
    Notification,
    Project,
    Report,
    ReviewerComment,
    RevokedToken,
    Scan,
    ScanSchedule,
    SearchHistory,
    SecurityAlert,
    User,
    UserSession,
)
from app.schemas.auth import (
    AccountDeleteRequest,
    AccountDeleteResponse,
    AuthLoginRequest,
    AuthRegisterRequest,
    PasswordChangeRequest,
    TokenResponse,
    UserProfileUpdateRequest,
    UserResponse,
    UserSessionResponse,
    UserSessionsListResponse,
)

# In-memory brute-force tracking keyed by (ip, identifier) and ip
_throttle_lock = threading.Lock()
_failed_attempts: dict[str, deque[float]] = defaultdict(deque)
_locked_until: dict[str, float] = {}


def reset_login_throttles() -> None:
    """Reset in-memory login rate limits (primarily for test isolation)."""
    with _throttle_lock:
        _failed_attempts.clear()
        _locked_until.clear()


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _format_iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    return _ensure_utc(dt).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_trusted_proxy(request: Optional[Request]) -> bool:
    if request is None or not request.client or not request.client.host:
        return False
    settings = get_settings()
    return request.client.host in settings.trusted_proxy_ip_set


def _extract_client_ip(request: Optional[Request]) -> str:
    if request is None:
        return "127.0.0.1"
    if _is_trusted_proxy(request):
        xff = request.headers.get("X-Forwarded-For", "")
        if xff:
            first_hop = xff.split(",")[0].strip()
            if first_hop:
                return first_hop[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "127.0.0.1"


def _derive_device_name(request: Optional[Request], explicit: Optional[str] = None) -> str:
    if explicit and explicit.strip():
        return explicit.strip()[:120]
    if request is None:
        return "API Client"
    ua = request.headers.get("User-Agent", "").strip()
    if not ua:
        return "Local Browser / API Client"
    lower = ua.lower()
    browser = "Browser"
    if "edg/" in lower:
        browser = "Microsoft Edge"
    elif "chrome/" in lower and "chromium" not in lower:
        browser = "Chrome"
    elif "firefox/" in lower:
        browser = "Firefox"
    elif "safari/" in lower and "chrome" not in lower:
        browser = "Safari"
    elif "python" in lower or "httpx" in lower or "testclient" in lower:
        browser = "Python API Client"

    os_name = "Unknown OS"
    if "windows" in lower:
        os_name = "Windows"
    elif "mac os" in lower or "macintosh" in lower:
        os_name = "macOS"
    elif "linux" in lower:
        os_name = "Linux"
    return f"{browser} ({os_name})"


def _check_login_throttle(client_ip: str, identifier: str) -> None:
    settings = get_settings()
    now = time.monotonic()
    key = f"{client_ip}:{identifier.lower()}"
    ip_key = f"ip:{client_ip}"
    with _throttle_lock:
        for k in (key, ip_key):
            until = _locked_until.get(k, 0.0)
            if until > now:
                remaining = max(1, int(until - now))
                raise RateLimitError(
                    message=f"Too many failed login attempts. Try again in {remaining} seconds.",
                    retry_after_seconds=remaining,
                )
            elif k in _locked_until:
                _locked_until.pop(k, None)

        bucket = _failed_attempts[key]
        while bucket and now - bucket[0] > settings.login_window_seconds:
            bucket.popleft()


def _record_failed_login(client_ip: str, identifier: str) -> None:
    settings = get_settings()
    now = time.monotonic()
    key = f"{client_ip}:{identifier.lower()}"
    ip_key = f"ip:{client_ip}"
    with _throttle_lock:
        for k, limit in ((key, settings.login_max_attempts), (ip_key, settings.login_max_attempts * 3)):
            bucket = _failed_attempts[k]
            while bucket and now - bucket[0] > settings.login_window_seconds:
                bucket.popleft()
            bucket.append(now)
            if len(bucket) >= limit:
                _locked_until[k] = now + settings.login_lockout_seconds


def _clear_failed_login(client_ip: str, identifier: str) -> None:
    key = f"{client_ip}:{identifier.lower()}"
    with _throttle_lock:
        _failed_attempts.pop(key, None)
        _locked_until.pop(key, None)


def to_user_response(user: User, session_id: Optional[str] = None) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        is_verified=user.is_verified,
        terms_accepted=user.terms_accepted,
        created_at=_format_iso(user.created_at) or "",
        updated_at=_format_iso(user.updated_at) or "",
        last_login_at=_format_iso(user.last_login_at),
        search_history_retention_days=user.search_history_retention_days,
        current_session_id=session_id,
    )


def _should_use_secure_cookie(request: Optional[Request]) -> bool:
    settings = get_settings()
    if settings.cookie_secure or settings.app_env.strip().lower() == "production":
        return True
    if request is not None:
        if request.url.scheme == "https":
            return True
        if _is_trusted_proxy(request) and request.headers.get("X-Forwarded-Proto", "").lower() == "https":
            return True
    return False


def _resolve_cookie_policy(request: Optional[Request]) -> tuple[bool, str]:
    """Return (secure, samesite) compatible with both same-origin Vite proxy and dual HTTPS ngrok tunnels."""
    settings = get_settings()
    secure = _should_use_secure_cookie(request)
    samesite = settings.cookie_samesite if settings.cookie_samesite in {"lax", "strict", "none"} else "lax"

    if request is not None and secure:
        origin = request.headers.get("Origin", "").strip().rstrip("/").lower()
        target_host = (
            (request.headers.get("X-Forwarded-Host") if _is_trusted_proxy(request) else None)
            or request.headers.get("Host")
            or ""
        ).strip().lower()
        if origin and target_host:
            origin_host = origin.split("://", 1)[-1].split("/", 1)[0]
            if origin_host != target_host and samesite == "lax":
                # Cross-origin HTTPS (e.g., separate frontend/backend ngrok tunnels) requires SameSite=None; Secure
                samesite = "none"

    if samesite == "none":
        secure = True
    return secure, samesite


def set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
    csrf_token: str,
    request: Optional[Request] = None,
) -> None:
    settings = get_settings()
    secure, samesite = _resolve_cookie_policy(request)
    access_max_age = settings.access_token_expire_minutes * 60
    refresh_max_age = settings.refresh_token_expire_days * 86400

    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=secure,
        samesite=samesite,  # type: ignore[arg-type]
        max_age=access_max_age,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=secure,
        samesite=samesite,  # type: ignore[arg-type]
        max_age=refresh_max_age,
        path="/api/v1/auth",
    )
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        httponly=False,
        secure=secure,
        samesite=samesite,  # type: ignore[arg-type]
        max_age=refresh_max_age,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key=ACCESS_COOKIE_NAME, path="/")
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/")


def _create_session_tokens(
    db: Session,
    user: User,
    request: Optional[Request] = None,
    device_name: Optional[str] = None,
) -> tuple[str, str, str, UserSession]:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    raw_refresh = generate_opaque_token(40)
    csrf_token = generate_opaque_token(24)
    jti = uuid.uuid4().hex
    session_id = f"SES-{uuid.uuid4().hex[:12].upper()}"

    session = UserSession(
        id=session_id,
        user_id=user.id,
        session_identifier_hash=hash_token(raw_refresh),
        access_jti=jti,
        device_name=_derive_device_name(request, device_name),
        ip_address=_extract_client_ip(request),
        user_agent=(request.headers.get("User-Agent", "")[:255] if request else ""),
        created_at=now,
        last_activity_at=now,
        expires_at=expires_at,
        revoked_at=None,
        is_active=True,
    )
    db.add(session)
    db.flush()

    access_token = create_access_token(
        subject=user.id,
        role=user.role,
        session_id=session.id,
        jti=jti,
    )
    return access_token, raw_refresh, csrf_token, session


def _derive_unique_username(db: Session, email: str, explicit_username: Optional[str]) -> str:
    if explicit_username is not None and explicit_username.strip():
        cleaned = validate_username_format(explicit_username)
        if db.query(User).filter(User.username == cleaned).first():
            raise ConflictError("Username is already registered.")
        return cleaned

    local_part = re.sub(r"[^A-Za-z0-9_.-]+", "_", email.split("@", 1)[0]).strip("._-") or "auditor"
    base = local_part[:48]
    if len(base) < 3:
        base = f"user_{base}"
    candidate = base
    while db.query(User).filter(User.username == candidate).first():
        candidate = f"{base[:40]}_{uuid.uuid4().hex[:6]}"
    return candidate


def _log_auth_event(
    db: Session,
    *,
    user_id: Optional[str],
    actor: str,
    action: str,
    resource_id: str = "",
    result: str = "SUCCESS",
    detail: str = "",
    metadata: Optional[dict[str, object]] = None,
) -> None:
    db.add(
        AuditLog(
            user_id=user_id,
            actor=actor[:120] or "system",
            action=action,
            resource_type="user",
            resource_id=resource_id,
            result=result,
            detail=detail,
            metadata_json=json.dumps(metadata or {}),
        )
    )


def register_user(
    db: Session,
    payload: AuthRegisterRequest,
    request: Optional[Request] = None,
) -> tuple[TokenResponse, str, str]:
    settings = get_settings()
    full_name = payload.full_name.strip()
    if len(full_name) < 2:
        raise AppBaseException(
            message="Full name must be at least 2 characters.",
            code="VALIDATION_ERROR",
            status_code=422,
            details={"field": "full_name"},
        )

    email = validate_email_format(payload.email)
    validate_password_strength(payload.password, field_name="password")

    if payload.password != payload.confirm_password:
        raise AppBaseException(
            message="Password confirmation does not match.",
            code="VALIDATION_ERROR",
            status_code=422,
            details={"field": "confirm_password"},
        )

    if not payload.terms_accepted:
        raise AppBaseException(
            message="You must accept the Terms of Service and Privacy Policy to register.",
            code="TERMS_REQUIRED",
            status_code=422,
            details={"field": "terms_accepted"},
        )

    if db.query(User).filter(User.email == email).first():
        raise ConflictError("An account with this email address already exists.")

    username = _derive_unique_username(db, email, payload.username)
    now = datetime.now(timezone.utc)
    raw_verification_token = generate_opaque_token(24)

    is_first = db.query(User).count() == 0
    user = User(
        username=username,
        email=email,
        full_name=full_name,
        password_hash=hash_password(payload.password),
        role="admin" if is_first else "auditor",
        is_active=True,
        is_verified=False,
        verification_token_hash=hash_token(raw_verification_token),
        verification_sent_at=now,
        terms_accepted=True,
        terms_accepted_at=now,
        last_login_at=now,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Account email or username is already registered.") from exc

    access_token, raw_refresh, csrf_token, session = _create_session_tokens(
        db, user, request=request, device_name=payload.device_name
    )
    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="USER_REGISTERED",
        resource_id=user.id,
        result="SUCCESS",
        detail="Registered local user (email verification pending)",
        metadata={"session_id": session.id, "is_verified": False},
    )
    db.commit()
    db.refresh(user)

    token_resp = TokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
        session_id=session.id,
        user=to_user_response(user, session_id=session.id),
        verification_status="PENDING_VERIFICATION",
        dev_verification_token=(
            raw_verification_token if settings.app_env in {"development", "test"} else None
        ),
    )
    return token_resp, raw_refresh, csrf_token


def verify_user_email(db: Session, token: str) -> UserResponse:
    token_hash = hash_token(token.strip())
    user = db.query(User).filter(User.verification_token_hash == token_hash).first()
    if not user:
        raise AppBaseException(
            message="Invalid or expired email verification token.",
            code="INVALID_VERIFICATION_TOKEN",
            status_code=400,
        )
    user.is_verified = True
    user.verification_token_hash = None
    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="EMAIL_VERIFIED",
        resource_id=user.id,
        result="SUCCESS",
        detail="Verified user email address",
    )
    db.commit()
    db.refresh(user)
    return to_user_response(user)


def resend_verification(db: Session, user: User) -> dict[str, Optional[str]]:
    settings = get_settings()
    if user.is_verified:
        return {"status": "already_verified", "dev_verification_token": None}
    raw_token = generate_opaque_token(24)
    user.verification_token_hash = hash_token(raw_token)
    user.verification_sent_at = datetime.now(timezone.utc)
    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="VERIFICATION_TOKEN_ISSUED",
        resource_id=user.id,
        detail="Issued local email verification token",
    )
    db.commit()
    return {
        "status": "pending_verification",
        "dev_verification_token": raw_token if settings.app_env in {"development", "test"} else None,
    }


def authenticate_user(
    db: Session,
    payload: AuthLoginRequest,
    request: Optional[Request] = None,
) -> tuple[TokenResponse, str, str]:
    settings = get_settings()
    raw_identifier = (payload.email or payload.username or "").strip()
    if not raw_identifier:
        raise AppBaseException(
            message="Email address is required to sign in.",
            code="VALIDATION_ERROR",
            status_code=422,
            details={"field": "email"},
        )

    client_ip = _extract_client_ip(request)
    _check_login_throttle(client_ip, raw_identifier)

    normalized_email = raw_identifier.lower()
    user = (
        db.query(User).filter(User.email == normalized_email).first()
        if "@" in raw_identifier
        else db.query(User).filter(User.username == raw_identifier).first()
    )
    # Fallback: if email login didn't match username or vice versa
    if not user and payload.email:
        user = db.query(User).filter(User.email == payload.email.strip().lower()).first()

    if not user:
        verify_dummy_password(payload.password)
        _record_failed_login(client_ip, raw_identifier)
        _log_auth_event(
            db,
            user_id=None,
            actor="anonymous",
            action="USER_LOGIN_FAILED",
            result="FAILURE",
            detail="Authentication failed (unknown or invalid credentials)",
            metadata={"ip": client_ip},
        )
        db.commit()
        raise AuthenticationError("Invalid email or password.")

    if not verify_password(payload.password, user.password_hash):
        _record_failed_login(client_ip, raw_identifier)
        _log_auth_event(
            db,
            user_id=user.id,
            actor=user.username,
            action="USER_LOGIN_FAILED",
            resource_id=user.id,
            result="FAILURE",
            detail="Authentication failed (invalid credentials)",
            metadata={"ip": client_ip},
        )
        db.commit()
        raise AuthenticationError("Invalid email or password.")

    if not user.is_active:
        _record_failed_login(client_ip, raw_identifier)
        _log_auth_event(
            db,
            user_id=user.id,
            actor=user.username,
            action="USER_LOGIN_BLOCKED",
            resource_id=user.id,
            result="BLOCKED",
            detail="Inactive account attempted sign-in",
        )
        db.commit()
        # Keep error generic to avoid enumerating disabled account state on credential checks
        raise AuthenticationError("Invalid email or password.")

    _clear_failed_login(client_ip, raw_identifier)
    now = datetime.now(timezone.utc)
    user.last_login_at = now
    access_token, raw_refresh, csrf_token, session = _create_session_tokens(
        db, user, request=request, device_name=payload.device_name
    )
    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="USER_LOGIN",
        resource_id=user.id,
        result="SUCCESS",
        detail="Authenticated session established",
        metadata={"session_id": session.id, "device": session.device_name},
    )
    db.commit()
    db.refresh(user)

    token_resp = TokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
        session_id=session.id,
        user=to_user_response(user, session_id=session.id),
        verification_status="VERIFIED" if user.is_verified else "PENDING_VERIFICATION",
    )
    return token_resp, raw_refresh, csrf_token


def refresh_user_session(
    db: Session,
    raw_refresh_token: Optional[str],
    request: Optional[Request] = None,
) -> tuple[TokenResponse, str, str]:
    settings = get_settings()
    if not raw_refresh_token or not raw_refresh_token.strip():
        raise AuthenticationError("Missing refresh token.")

    token_hash = hash_token(raw_refresh_token.strip())
    session = (
        db.query(UserSession)
        .filter(UserSession.session_identifier_hash == token_hash)
        .first()
    )
    if not session:
        raise AuthenticationError("Invalid or rotated refresh token.")

    now = datetime.now(timezone.utc)
    if not session.is_active or session.revoked_at is not None:
        # Replay of a previously revoked session token: revoke all active sessions for safety
        active_sessions = (
            db.query(UserSession)
            .filter(UserSession.user_id == session.user_id, UserSession.is_active.is_(True))
            .all()
        )
        for s in active_sessions:
            s.is_active = False
            s.revoked_at = now
        _log_auth_event(
            db,
            user_id=session.user_id,
            actor="security-guard",
            action="REFRESH_REPLAY_DETECTED",
            resource_id=session.user_id,
            result="BLOCKED",
            detail="Revoked all sessions after refresh token reuse attempt",
        )
        db.commit()
        raise AuthenticationError("Session has been revoked.")

    if _ensure_utc(session.expires_at) <= now:
        session.is_active = False
        session.revoked_at = now
        db.commit()
        raise AuthenticationError("Session has expired. Please sign in again.")

    user = db.query(User).filter(User.id == session.user_id, User.is_active.is_(True)).first()
    if not user:
        raise AuthenticationError("User account is inactive or unavailable.")

    # Blacklist previous access token jti on rotation
    if session.access_jti and not db.query(RevokedToken).filter(RevokedToken.jti == session.access_jti).first():
        db.add(
            RevokedToken(
                jti=session.access_jti,
                user_id=user.id,
                expires_at=now + timedelta(minutes=settings.access_token_expire_minutes),
            )
        )

    # Rotate refresh secret & access JTI in place on the active session
    new_raw_refresh = generate_opaque_token(40)
    new_csrf = generate_opaque_token(24)
    new_jti = uuid.uuid4().hex
    session.session_identifier_hash = hash_token(new_raw_refresh)
    session.access_jti = new_jti
    session.last_activity_at = now
    session.expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    if request is not None:
        session.ip_address = _extract_client_ip(request)

    new_access_token = create_access_token(
        subject=user.id,
        role=user.role,
        session_id=session.id,
        jti=new_jti,
    )
    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="TOKEN_REFRESHED",
        resource_id=session.id,
        result="SUCCESS",
        detail="Rotated refresh token and access JWT",
    )
    db.commit()

    token_resp = TokenResponse(
        access_token=new_access_token,
        expires_in=settings.access_token_expire_minutes * 60,
        session_id=session.id,
        user=to_user_response(user, session_id=session.id),
        verification_status="VERIFIED" if user.is_verified else "PENDING_VERIFICATION",
    )
    return token_resp, new_raw_refresh, new_csrf


def logout_current_session(
    db: Session,
    user: User,
    session_id: Optional[str],
    access_jti: Optional[str],
) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    if access_jti and not db.query(RevokedToken).filter(RevokedToken.jti == access_jti).first():
        db.add(RevokedToken(jti=access_jti, user_id=user.id, expires_at=now))

    if session_id:
        session = (
            db.query(UserSession)
            .filter(UserSession.id == session_id, UserSession.user_id == user.id)
            .first()
        )
        if session:
            session.is_active = False
            session.revoked_at = now

    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="USER_LOGOUT",
        resource_id=session_id or user.id,
        result="SUCCESS",
        detail="User signed out and current session invalidated",
    )
    db.commit()
    return {"status": "logged_out", "session_id": session_id or ""}


def list_user_sessions(
    db: Session,
    user: User,
    current_session_id: Optional[str],
) -> UserSessionsListResponse:
    now = datetime.now(timezone.utc)
    rows = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id)
        .order_by(UserSession.last_activity_at.desc())
        .all()
    )
    items: list[UserSessionResponse] = []
    active_count = 0
    for row in rows:
        expired = _ensure_utc(row.expires_at) <= now
        effective_active = bool(row.is_active and row.revoked_at is None and not expired)
        if effective_active:
            active_count += 1
        items.append(
            UserSessionResponse(
                id=row.id,
                device_name=row.device_name,
                ip_address=row.ip_address,
                created_at=_format_iso(row.created_at) or "",
                last_activity_at=_format_iso(row.last_activity_at) or "",
                expires_at=_format_iso(row.expires_at) or "",
                revoked_at=_format_iso(row.revoked_at),
                is_active=effective_active,
                is_current=(current_session_id is not None and row.id == current_session_id),
            )
        )
    return UserSessionsListResponse(items=items, active_count=active_count)


def revoke_session_by_id(
    db: Session,
    user: User,
    session_id: str,
) -> dict[str, object]:
    session = (
        db.query(UserSession)
        .filter(UserSession.id == session_id, UserSession.user_id == user.id)
        .first()
    )
    if not session:
        raise NotFoundError("Session", session_id)

    now = datetime.now(timezone.utc)
    session.is_active = False
    session.revoked_at = now
    if session.access_jti and not db.query(RevokedToken).filter(RevokedToken.jti == session.access_jti).first():
        db.add(RevokedToken(jti=session.access_jti, user_id=user.id, expires_at=session.expires_at))

    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="SESSION_REVOKED",
        resource_id=session.id,
        result="SUCCESS",
        detail=f"Revoked session {session.id}",
    )
    db.commit()
    return {"revoked": True, "session_id": session.id}


def revoke_other_sessions(
    db: Session,
    user: User,
    current_session_id: Optional[str],
) -> dict[str, int]:
    now = datetime.now(timezone.utc)
    query = db.query(UserSession).filter(
        UserSession.user_id == user.id,
        UserSession.is_active.is_(True),
    )
    if current_session_id:
        query = query.filter(UserSession.id != current_session_id)

    others = query.all()
    count = 0
    for s in others:
        s.is_active = False
        s.revoked_at = now
        if s.access_jti and not db.query(RevokedToken).filter(RevokedToken.jti == s.access_jti).first():
            db.add(RevokedToken(jti=s.access_jti, user_id=user.id, expires_at=s.expires_at))
        count += 1

    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="OTHER_SESSIONS_REVOKED",
        resource_id=user.id,
        result="SUCCESS",
        detail=f"Revoked {count} other active session(s)",
    )
    db.commit()
    return {"revoked_count": count}


def update_user_profile(
    db: Session,
    user: User,
    payload: UserProfileUpdateRequest,
    current_session_id: Optional[str] = None,
) -> tuple[UserResponse, Optional[str]]:
    settings = get_settings()
    dev_token: Optional[str] = None
    changed_fields: list[str] = []

    if payload.full_name is not None:
        cleaned_name = payload.full_name.strip()
        if len(cleaned_name) < 2:
            raise AppBaseException(
                message="Full name must be at least 2 characters.",
                code="VALIDATION_ERROR",
                status_code=422,
            )
        if cleaned_name != user.full_name:
            user.full_name = cleaned_name
            changed_fields.append("full_name")

    if payload.email is not None:
        cleaned_email = validate_email_format(payload.email)
        if cleaned_email != user.email:
            existing = db.query(User).filter(User.email == cleaned_email, User.id != user.id).first()
            if existing:
                raise ConflictError("Email address is already in use by another account.")
            raw_token = generate_opaque_token(24)
            user.email = cleaned_email
            user.is_verified = False
            user.verification_token_hash = hash_token(raw_token)
            user.verification_sent_at = datetime.now(timezone.utc)
            changed_fields.append("email")
            if settings.app_env in {"development", "test"}:
                dev_token = raw_token

    if payload.search_history_retention_days is not None:
        new_retention: Optional[int] = (
            None if payload.search_history_retention_days == 0 else int(payload.search_history_retention_days)
        )
        if new_retention != user.search_history_retention_days:
            user.search_history_retention_days = new_retention
            changed_fields.append("search_history_retention_days")
            if new_retention is not None:
                cutoff = datetime.now(timezone.utc) - timedelta(days=new_retention)
                db.query(SearchHistory).filter(
                    SearchHistory.user_id == user.id,
                    SearchHistory.created_at < cutoff,
                ).delete(synchronize_session=False)

    if changed_fields:
        _log_auth_event(
            db,
            user_id=user.id,
            actor=user.username,
            action="USER_PROFILE_UPDATED",
            resource_id=user.id,
            result="SUCCESS",
            detail=f"Updated profile fields: {', '.join(changed_fields)}",
        )
        db.commit()
        db.refresh(user)

    return to_user_response(user, session_id=current_session_id), dev_token


def change_user_password(
    db: Session,
    user: User,
    payload: PasswordChangeRequest,
    current_session_id: Optional[str] = None,
    request: Optional[Request] = None,
) -> tuple[TokenResponse, str, str]:
    if not verify_password(payload.current_password, user.password_hash):
        raise AuthenticationError("Current password is incorrect.")

    validate_password_strength(payload.new_password, field_name="new_password")
    if payload.new_password != payload.confirm_new_password:
        raise AppBaseException(
            message="New password confirmation does not match.",
            code="VALIDATION_ERROR",
            status_code=422,
            details={"field": "confirm_new_password"},
        )
    if payload.new_password == payload.current_password:
        raise AppBaseException(
            message="New password must differ from your current password.",
            code="VALIDATION_ERROR",
            status_code=422,
            details={"field": "new_password"},
        )

    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.new_password)

    # Revoke ALL existing sessions on password change, then issue a fresh rotated session for caller
    active_sessions = (
        db.query(UserSession)
        .filter(UserSession.user_id == user.id, UserSession.is_active.is_(True))
        .all()
    )
    for s in active_sessions:
        s.is_active = False
        s.revoked_at = now
        if s.access_jti and not db.query(RevokedToken).filter(RevokedToken.jti == s.access_jti).first():
            db.add(RevokedToken(jti=s.access_jti, user_id=user.id, expires_at=s.expires_at))

    access_token, raw_refresh, csrf_token, new_session = _create_session_tokens(
        db, user, request=request
    )
    _log_auth_event(
        db,
        user_id=user.id,
        actor=user.username,
        action="PASSWORD_CHANGED",
        resource_id=user.id,
        result="SUCCESS",
        detail="Password updated and previous sessions invalidated",
        metadata={"previous_session_id": current_session_id or "", "new_session_id": new_session.id},
    )
    db.commit()
    db.refresh(user)

    settings = get_settings()
    token_resp = TokenResponse(
        access_token=access_token,
        expires_in=settings.access_token_expire_minutes * 60,
        session_id=new_session.id,
        user=to_user_response(user, session_id=new_session.id),
        verification_status="VERIFIED" if user.is_verified else "PENDING_VERIFICATION",
    )
    return token_resp, raw_refresh, csrf_token


def delete_user_account(
    db: Session,
    user: User,
    payload: AccountDeleteRequest,
) -> AccountDeleteResponse:
    if payload.confirmation_text.strip().upper() != "DELETE":
        raise AppBaseException(
            message="Type DELETE to confirm permanent account removal.",
            code="CONFIRMATION_REQUIRED",
            status_code=422,
            details={"field": "confirmation_text"},
        )
    if not verify_password(payload.password, user.password_hash):
        raise AuthenticationError("Invalid password confirmation.")

    now = datetime.now(timezone.utc)
    sessions = db.query(UserSession).filter(UserSession.user_id == user.id).all()
    for s in sessions:
        if s.access_jti and not db.query(RevokedToken).filter(RevokedToken.jti == s.access_jti).first():
            db.add(RevokedToken(jti=s.access_jti, user_id=user.id, expires_at=now))

    user_id = user.id
    # Record compliance audit entry before deleting the personal User row.
    # Projects, scans, findings, evidence, and reports remain preserved (SET NULL on owner_id).
    _log_auth_event(
        db,
        user_id=None,
        actor=f"deleted:{user_id}",
        action="USER_ACCOUNT_DELETED",
        resource_id=user_id,
        result="SUCCESS",
        detail="Deleted user credentials, active sessions, and personal search history; compliance records retained.",
    )
    db.query(Project).filter(Project.owner_id == user_id).update(
        {Project.owner_id: None, Project.is_legacy_unassigned: True}, synchronize_session=False
    )
    for model in (
        ApplicabilityAssessment,
        Scan,
        Finding,
        Evidence,
        DsarTestRecord,
        Report,
        ManualEvidence,
        ReviewerComment,
        ScanSchedule,
        SecurityAlert,
        Notification,
    ):
        updates: dict = {model.user_id: None}
        if hasattr(model, "is_legacy_unassigned"):
            updates[model.is_legacy_unassigned] = True
        db.query(model).filter(model.user_id == user_id).update(
            updates, synchronize_session=False
        )
    db.query(SearchHistory).filter(SearchHistory.user_id == user_id).delete(synchronize_session=False)
    db.delete(user)
    db.commit()

    return AccountDeleteResponse(
        deleted=True,
        message="Account, active sessions, and personal search history deleted. Compliance projects, scans, findings, evidence, and audit trails were preserved.",
        retained_compliance_records=True,
    )
