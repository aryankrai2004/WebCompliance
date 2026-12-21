from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.compliance import NotificationListResponse, NotificationResponse
from app.services import notification_service

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=NotificationListResponse)
def list_notifications(
    is_read: Optional[bool] = Query(default=None),
    notification_type: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> NotificationListResponse:
    return notification_service.list_notifications(
        db,
        user=user,
        is_read=is_read,
        notification_type=notification_type,
        limit=limit,
        offset=offset,
    )


@router.post("/{notification_id}/read", response_model=NotificationResponse)
def mark_read(
    notification_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> NotificationResponse:
    return notification_service.mark_notification_read(db, notification_id, user=user)


@router.post("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, int]:
    return notification_service.mark_all_notifications_read(db, user=user)


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_notification(
    notification_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> None:
    notification_service.delete_notification(db, notification_id, user=user)
