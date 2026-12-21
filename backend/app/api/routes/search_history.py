from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.permissions import require_authenticated_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.search_history import (
    SearchHistoryCreateRequest,
    SearchHistoryDeleteResult,
    SearchHistoryItemResponse,
    SearchHistoryListResponse,
)
from app.services import search_history_service

router = APIRouter(prefix="/search-history", tags=["Search History"])


@router.get("", response_model=SearchHistoryListResponse)
def list_search_history(
    q: Optional[str] = Query(default=None, max_length=255),
    category: Optional[str] = Query(default=None, max_length=64),
    date_from: Optional[str] = Query(default=None, max_length=40),
    date_to: Optional[str] = Query(default=None, max_length=40),
    sort: Literal["newest", "oldest"] = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SearchHistoryListResponse:
    return search_history_service.list_search_history(
        db,
        user,
        q=q,
        category=category,
        date_from=date_from,
        date_to=date_to,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=SearchHistoryItemResponse, status_code=status.HTTP_201_CREATED)
def record_search_history(
    payload: SearchHistoryCreateRequest,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SearchHistoryItemResponse:
    return search_history_service.record_search_history(db, user, payload)


# Static path registered BEFORE /{history_id}
@router.delete("/older-than/{days}", response_model=SearchHistoryDeleteResult)
def delete_search_history_older_than(
    days: int = Path(..., ge=1, le=3650),
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SearchHistoryDeleteResult:
    return search_history_service.delete_search_history_older_than(db, user, days)


@router.get("/{history_id}", response_model=SearchHistoryItemResponse)
def get_search_history_entry(
    history_id: str,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SearchHistoryItemResponse:
    return search_history_service.get_search_history_entry(db, user, history_id)


@router.delete("/{history_id}", response_model=SearchHistoryDeleteResult)
def delete_search_history_entry(
    history_id: str,
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SearchHistoryDeleteResult:
    return search_history_service.delete_search_history_entry(db, user, history_id)


@router.delete("", response_model=SearchHistoryDeleteResult)
def clear_search_history(
    last_days: Optional[int] = Query(default=None, ge=1, le=3650),
    date_from: Optional[str] = Query(default=None, max_length=40),
    date_to: Optional[str] = Query(default=None, max_length=40),
    user: User = Depends(require_authenticated_user),
    db: Session = Depends(get_db),
) -> SearchHistoryDeleteResult:
    return search_history_service.clear_search_history(
        db, user, last_days=last_days, date_from=date_from, date_to=date_to
    )
