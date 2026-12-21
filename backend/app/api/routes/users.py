from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Body, Depends, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.permissions import require_authenticated_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.auth import (
    AccountDeleteRequest,
    AccountDeleteResponse,
    PasswordChangeRequest,
    TokenResponse,
    UserProfileUpdateRequest,
    UserResponse,
)
from app.schemas.compliance import ResetAssessmentDataRequest, ResetAssessmentDataResponse
from app.services import auth_service, reset_service

router = APIRouter(prefix="/users", tags=["Users & Account Management"])
account_router = APIRouter(prefix="/account", tags=["Users & Account Management"])


class ProfileUpdateResult(BaseModel):
    user: UserResponse
    dev_verification_token: Optional[str] = None


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    request: Request,
    user: User = Depends(require_authenticated_user),
) -> UserResponse:
    return auth_service.to_user_response(
        user, session_id=getattr(request.state, "session_id", None)
    )


@router.put("/me", response_model=ProfileUpdateResult)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    request: Request,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> ProfileUpdateResult:
    updated, dev_token = auth_service.update_user_profile(
        db,
        user,
        payload,
        current_session_id=getattr(request.state, "session_id", None),
    )
    return ProfileUpdateResult(user=updated, dev_verification_token=dev_token)


@router.put("/me/password", response_model=TokenResponse)
def change_my_password(
    payload: PasswordChangeRequest,
    request: Request,
    response: Response,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> TokenResponse:
    token_resp, raw_refresh, csrf_token = auth_service.change_user_password(
        db,
        user,
        payload,
        current_session_id=getattr(request.state, "session_id", None),
        request=request,
    )
    auth_service.set_auth_cookies(
        response,
        access_token=token_resp.access_token,
        refresh_token=raw_refresh,
        csrf_token=csrf_token,
        request=request,
    )
    return token_resp


@router.post("/me/reset-data", response_model=ResetAssessmentDataResponse)
def reset_my_assessment_data(
    payload: ResetAssessmentDataRequest = Body(...),
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> ResetAssessmentDataResponse:
    return reset_service.reset_user_assessment_data(db, payload, user=user)


@account_router.post("/reset-data", response_model=ResetAssessmentDataResponse)
def reset_account_assessment_data(
    payload: ResetAssessmentDataRequest = Body(...),
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> ResetAssessmentDataResponse:
    return reset_service.reset_user_assessment_data(db, payload, user=user)


@router.delete("/me", response_model=AccountDeleteResponse)
def delete_my_account(
    response: Response,
    payload: AccountDeleteRequest = Body(...),
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> AccountDeleteResponse:
    result = auth_service.delete_user_account(db, user, payload)
    auth_service.clear_auth_cookies(response)
    return result
