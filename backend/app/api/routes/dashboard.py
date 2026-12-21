from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.services.dashboard_service import get_dashboard_summary
from app.services.findings_service import list_findings

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(
    days: Optional[int] = Query(default=None, ge=1, le=365),
    project_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    user=Depends(get_optional_current_user),
) -> dict[str, Any]:
    return get_dashboard_summary(db, user=user, days=days, project_id=project_id)


@router.get("/activity")
def dashboard_activity(
    db: Session = Depends(get_db),
    user=Depends(get_optional_current_user),
) -> dict[str, Any]:
    summary = get_dashboard_summary(db, user=user)
    return {
        "activity7d": summary["activity7d"],
        "recentActivity": summary["recentActivity"],
    }


@router.get("/findings")
def dashboard_findings(
    db: Session = Depends(get_db),
    user=Depends(get_optional_current_user),
) -> list[dict[str, Any]]:
    return [f.model_dump(by_alias=True) for f in list_findings(db, user=user)[:10]]
