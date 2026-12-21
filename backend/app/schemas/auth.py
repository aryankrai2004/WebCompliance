from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: Optional[object] = None


class AuthRegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    username: Optional[str] = Field(default=None, min_length=3, max_length=64)
    password: str = Field(min_length=10, max_length=128)
    confirm_password: str = Field(min_length=1, max_length=128)
    terms_accepted: bool = False
    device_name: Optional[str] = Field(default=None, max_length=120)


class AuthLoginRequest(BaseModel):
    email: Optional[str] = Field(default=None, max_length=255)
    username: Optional[str] = Field(default=None, max_length=120)
    password: str = Field(min_length=1, max_length=128)
    device_name: Optional[str] = Field(default=None, max_length=120)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=8, max_length=256)


class RefreshTokenRequest(BaseModel):
    refresh_token: Optional[str] = Field(default=None, max_length=512)


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    terms_accepted: bool
    created_at: str
    updated_at: str
    last_login_at: Optional[str] = None
    search_history_retention_days: Optional[int] = None
    current_session_id: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    session_id: str
    user: UserResponse
    verification_status: str = "PENDING_VERIFICATION"
    dev_verification_token: Optional[str] = None


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    email: Optional[str] = Field(default=None, min_length=5, max_length=255)
    search_history_retention_days: Optional[Literal[0, 7, 30, 90]] = None


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)
    confirm_new_password: str = Field(min_length=1, max_length=128)


class AccountDeleteRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    confirmation_text: str = Field(min_length=1, max_length=32)


class AccountDeleteResponse(BaseModel):
    deleted: bool = True
    message: str
    retained_compliance_records: bool = True


class UserSessionResponse(BaseModel):
    id: str
    device_name: str
    ip_address: str
    created_at: str
    last_activity_at: str
    expires_at: str
    revoked_at: Optional[str] = None
    is_active: bool
    is_current: bool = False


class UserSessionsListResponse(BaseModel):
    items: list[UserSessionResponse]
    active_count: int
