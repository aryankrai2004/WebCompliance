from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.permissions import assert_resource_owner, owner_filter
from app.database.models import Notification, User
from app.privacy.redaction.redactor import redact_text
from app.schemas.compliance import NotificationListResponse, NotificationResponse


def _fmt(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.strftime("%Y-%m-%d %H:%M")


def to_notification_response(row: Notification) -> NotificationResponse:
    return NotificationResponse(
        id=row.id,
        user_id=row.user_id,
        project_id=row.project_id,
        scan_id=row.scan_id,
        alert_id=row.alert_id,
        notification_type=row.notification_type,
        title=row.title,
        message=row.message,
        severity=row.severity,
        read=row.is_read,
        created_at=_fmt(row.created_at),
        read_at=_fmt(row.read_at) or None,
        related_url=row.related_url,
    )


def create_notification(
    db: Session,
    *,
    notification_type: str,
    title: str,
    message: str,
    severity: str = "Info",
    user_id: Optional[str] = None,
    project_id: Optional[str] = None,
    scan_id: Optional[str] = None,
    alert_id: Optional[str] = None,
    related_url: str = "",
    commit: bool = False,
) -> Notification:
    item = Notification(
        user_id=user_id,
        project_id=project_id,
        scan_id=scan_id,
        alert_id=alert_id,
        notification_type=notification_type,
        title=redact_text(title, 250),
        message=redact_text(message, 1000),
        severity=severity,
        is_read=False,
        related_url=related_url[:500],
    )
    db.add(item)
    if commit:
        db.commit()
        db.refresh(item)
    return item


def list_notifications(
    db: Session,
    *,
    user: Optional[User] = None,
    is_read: Optional[bool] = None,
    notification_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> NotificationListResponse:
    base = db.query(Notification).filter(*owner_filter(Notification, user))
    q = base
    if is_read is not None:
        q = q.filter(Notification.is_read.is_(is_read))
    if notification_type:
        q = q.filter(Notification.notification_type == notification_type)

    total = q.count()
    unread_count = base.filter(Notification.is_read.is_(False)).count()
    rows = (
        q.order_by(Notification.created_at.desc())
        .offset(max(0, offset))
        .limit(min(200, max(1, limit)))
        .all()
    )
    return NotificationListResponse(
        items=[to_notification_response(r) for r in rows],
        total=total,
        unread_count=unread_count,
    )


def mark_notification_read(
    db: Session, notification_id: str, *, user: Optional[User] = None
) -> NotificationResponse:
    row = db.query(Notification).filter(Notification.id == notification_id).first()
    assert_resource_owner(row, user, "Notification", notification_id)
    assert row is not None
    if not row.is_read:
        row.is_read = True
        row.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(row)
    return to_notification_response(row)


def mark_all_notifications_read(
    db: Session, *, user: Optional[User] = None
) -> dict[str, int]:
    now = datetime.now(timezone.utc)
    unread_rows = (
        db.query(Notification)
        .filter(*owner_filter(Notification, user), Notification.is_read.is_(False))
        .all()
    )
    for row in unread_rows:
        row.is_read = True
        row.read_at = now
    db.commit()
    return {"marked_read": len(unread_rows)}


def delete_notification(
    db: Session, notification_id: str, *, user: Optional[User] = None
) -> None:
    row = db.query(Notification).filter(Notification.id == notification_id).first()
    assert_resource_owner(row, user, "Notification", notification_id)
    db.delete(row)
    db.commit()
