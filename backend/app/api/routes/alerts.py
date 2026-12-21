from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.compliance import (
    AlertActionRequest,
    AlertListResponse,
    AlertPatchRequest,
    AlertSummaryResponse,
    SecurityAlertResponse,
)
from app.services import alert_service

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=AlertListResponse)
def list_alerts(
    severity: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    framework: Optional[str] = Query(default=None),
    project_id: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    sort: str = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> AlertListResponse:
    return alert_service.list_alerts(
        db,
        user=user,
        severity=severity,
        status=status,
        framework=framework,
        project_id=project_id,
        date_from=date_from,
        date_to=date_to,
        search=search,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/summary", response_model=AlertSummaryResponse)
def get_alert_summary(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> AlertSummaryResponse:
    return alert_service.get_alert_summary(db, user=user)


@router.get("/unread-count")
def get_unread_alert_count(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, int]:
    return {"unreadCount": alert_service.get_unread_alert_count(db, user=user)}


@router.post("/mark-all-read")
def mark_all_alerts_read(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, int]:
    return alert_service.mark_all_alerts_read(db, user=user)


@router.delete("")
def clear_alerts(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, int]:
    return alert_service.clear_alerts(db, user=user)


@router.get("/{alert_id}", response_model=SecurityAlertResponse)
def get_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SecurityAlertResponse:
    return alert_service.get_alert(db, alert_id, user=user)


@router.get("/{alert_id}/history")
def get_alert_history(
    alert_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[dict[str, str]]:
    return alert_service.get_alert_history(db, alert_id, user=user)


@router.patch("/{alert_id}", response_model=SecurityAlertResponse)
def patch_alert(
    alert_id: str,
    payload: AlertPatchRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SecurityAlertResponse:
    actor = user.username if user else "auditor"
    return alert_service.patch_alert(db, alert_id, payload, user=user, actor=actor)


@router.post("/{alert_id}/acknowledge", response_model=SecurityAlertResponse)
def acknowledge_alert(
    alert_id: str,
    payload: AlertActionRequest | None = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SecurityAlertResponse:
    actor = user.username if user else "auditor"
    return alert_service.transition_alert_status(
        db, alert_id, "ACKNOWLEDGED", user=user, actor=actor, note=payload.note if payload else ""
    )


@router.post("/{alert_id}/resolve", response_model=SecurityAlertResponse)
def resolve_alert(
    alert_id: str,
    payload: AlertActionRequest | None = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SecurityAlertResponse:
    actor = user.username if user else "auditor"
    return alert_service.transition_alert_status(
        db, alert_id, "RESOLVED", user=user, actor=actor, note=payload.note if payload else ""
    )


@router.post("/{alert_id}/dismiss", response_model=SecurityAlertResponse)
def dismiss_alert(
    alert_id: str,
    payload: AlertActionRequest | None = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SecurityAlertResponse:
    actor = user.username if user else "auditor"
    return alert_service.transition_alert_status(
        db, alert_id, "DISMISSED", user=user, actor=actor, note=payload.note if payload else ""
    )


@router.post("/{alert_id}/reopen", response_model=SecurityAlertResponse)
def reopen_alert(
    alert_id: str,
    payload: AlertActionRequest | None = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SecurityAlertResponse:
    actor = user.username if user else "auditor"
    return alert_service.transition_alert_status(
        db, alert_id, "OPEN", user=user, actor=actor, note=payload.note if payload else ""
    )
