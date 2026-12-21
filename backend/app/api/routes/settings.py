from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.compliance import AppSettingsSchema
from app.services import settings_service

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("", response_model=AppSettingsSchema)
def get_settings(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> AppSettingsSchema:
    return settings_service.get_workspace_settings(db, user=user)


@router.put("", response_model=AppSettingsSchema)
def update_settings(
    payload: AppSettingsSchema,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> AppSettingsSchema:
    actor = user.username if user else "auditor"
    return settings_service.save_workspace_settings(db, payload, actor=actor, user=user)
