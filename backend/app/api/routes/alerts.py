from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.compliance import AlertActionRequest, AlertListResponse, SecurityAlertResponse
from app.services import alert_service

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=AlertListResponse)
def list_alerts(
    severity: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    project_id: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> AlertListResponse:
    return alert_service.list_alerts(
        db,
        severity=severity,
        status=status,
        project_id=project_id,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )


@router.get("/{alert_id}", response_model=SecurityAlertResponse)
def get_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> SecurityAlertResponse:
    return alert_service.get_alert(db, alert_id)


@router.post("/{alert_id}/acknowledge", response_model=SecurityAlertResponse)
def acknowledge_alert(
    alert_id: str,
    payload: AlertActionRequest | None = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SecurityAlertResponse:
    actor = user.username if user else "auditor"
    return alert_service.transition_alert_status(
        db, alert_id, "ACKNOWLEDGED", actor=actor, note=payload.note if payload else ""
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
        db, alert_id, "RESOLVED", actor=actor, note=payload.note if payload else ""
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
        db, alert_id, "OPEN", actor=actor, note=payload.note if payload else ""
    )
