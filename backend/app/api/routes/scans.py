from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.jobs.worker import schedule_background_scan
from app.schemas.scan import (
    ScanCreateRequest,
    ScanExecutionResponse,
    ScanRecordResponse,
    UrlValidateRequest,
    UrlValidateResponse,
)
from app.schemas.search_history import SearchHistoryCreateRequest
from app.services import scan_service, search_history_service

router = APIRouter(prefix="/scans", tags=["Scans"])


@router.post("/validate-url", response_model=UrlValidateResponse)
def validate_url(
    payload: UrlValidateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> UrlValidateResponse:
    result = scan_service.validate_url_preflight(payload.url)
    if user is not None:
        search_history_service.record_search_history(
            db,
            user,
            SearchHistoryCreateRequest(query=payload.url, category="website_lookup"),
        )
    return result


@router.post("", response_model=ScanExecutionResponse, status_code=status.HTTP_201_CREATED)
async def create_scan(
    payload: ScanCreateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ScanExecutionResponse:
    actor = user.username if user else "auditor"
    scan = scan_service.create_scan(db, payload, actor=actor)
    settings = get_settings()
    if settings.worker_mode == "embedded" or payload.synthetic_account is not None:
        schedule_background_scan(scan.id)
    return scan_service.to_scan_execution_response(scan)


@router.get("", response_model=list[ScanRecordResponse])
def list_scans(
    project_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    framework: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> list[ScanRecordResponse]:
    return scan_service.list_scans(
        db,
        project_id=project_id,
        status=status,
        framework=framework,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )


@router.get("/compare")
def compare_scans(
    baseline: str = Query(...),
    current: str = Query(...),
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> dict[str, Any]:
    return scan_service.compare_scans(db, baseline, current)


@router.get("/{scan_id}", response_model=ScanExecutionResponse)
def get_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> ScanExecutionResponse:
    return scan_service.get_scan(db, scan_id)


@router.get("/{scan_id}/progress", response_model=ScanExecutionResponse)
def get_scan_progress(
    scan_id: str,
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> ScanExecutionResponse:
    return scan_service.get_scan(db, scan_id)


@router.post("/{scan_id}/pause", response_model=ScanExecutionResponse)
def pause_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> ScanExecutionResponse:
    return scan_service.pause_scan(db, scan_id)


@router.post("/{scan_id}/resume", response_model=ScanExecutionResponse)
def resume_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> ScanExecutionResponse:
    return scan_service.resume_scan(db, scan_id)


@router.post("/{scan_id}/cancel", response_model=ScanExecutionResponse)
def cancel_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> ScanExecutionResponse:
    return scan_service.cancel_scan(db, scan_id)


@router.post("/{scan_id}/retest", response_model=ScanExecutionResponse, status_code=status.HTTP_201_CREATED)
async def retest_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ScanExecutionResponse:
    actor = user.username if user else "auditor"
    scan = scan_service.create_retest_scan(db, scan_id, actor=actor)
    if get_settings().worker_mode == "embedded":
        schedule_background_scan(scan.id)
    return scan_service.to_scan_execution_response(scan)
