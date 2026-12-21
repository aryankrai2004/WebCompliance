from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.compliance import ReportGenerateRequest, ReportRecordResponse
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("", response_model=list[ReportRecordResponse])
def list_reports(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[ReportRecordResponse]:
    return report_service.list_reports(db, user=user)


@router.post("", response_model=ReportRecordResponse, status_code=status.HTTP_201_CREATED)
@router.post("/generate", response_model=ReportRecordResponse, status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ReportRecordResponse:
    actor = user.full_name if user else "Auditor"
    return report_service.generate_report(db, payload, generated_by=actor, user=user)


@router.delete("")
def delete_all_reports(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, int]:
    actor = user.username if user else "auditor"
    return report_service.delete_all_reports(db, user=user, actor=actor)


@router.get("/{report_id}", response_model=ReportRecordResponse)
def get_report(
    report_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ReportRecordResponse:
    return report_service.get_report(db, report_id, user=user)


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> None:
    actor = user.username if user else "auditor"
    report_service.delete_report(db, report_id, user=user, actor=actor)


@router.get("/{report_id}/download")
@router.get("/{report_id}/export")
def download_report(
    report_id: str,
    format: Literal["pdf", "xlsx", "json", "csv"] = Query(default="pdf"),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> FileResponse:
    file_path = report_service.get_report_file_path(db, report_id, format, user=user)
    media_types = {
        "pdf": "application/pdf",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "json": "application/json",
        "csv": "text/csv",
    }
    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type=media_types[format],
    )
