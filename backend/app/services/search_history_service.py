from __future__ import annotations

from datetime import datetime, timedelta, timezone
from math import ceil
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import AppBaseException, NotFoundError
from app.database.models import AuditLog, Project, Scan, SearchHistory, User
from app.privacy.redaction.redactor import redact_text, redact_url
from app.schemas.search_history import (
    SearchHistoryCreateRequest,
    SearchHistoryDeleteResult,
    SearchHistoryItemResponse,
    SearchHistoryListResponse,
)


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _format_iso(dt: datetime) -> str:
    return _ensure_utc(dt).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_date_boundary(raw: str, end_of_day: bool = False) -> datetime:
    cleaned = raw.strip()
    try:
        dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
        if len(cleaned) == 10 and end_of_day:
            dt = dt.replace(hour=23, minute=59, second=59, microsecond=999999)
        return _ensure_utc(dt)
    except ValueError as exc:
        raise AppBaseException(
            message=f"Invalid date filter '{raw}'. Expected YYYY-MM-DD or ISO-8601 timestamp.",
            code="VALIDATION_ERROR",
            status_code=422,
        ) from exc


def sanitize_search_query(raw_query: str) -> str:
    cleaned = " ".join(raw_query.strip().split())
    if not cleaned:
        raise AppBaseException(
            message="Search query cannot be empty.",
            code="VALIDATION_ERROR",
            status_code=422,
        )
    if "://" in cleaned:
        cleaned = redact_url(cleaned)
    cleaned = redact_text(cleaned, max_length=512)
    return cleaned[:512]


def prune_expired_history_for_user(db: Session, user: User) -> int:
    retention = user.search_history_retention_days
    if retention is None or retention <= 0:
        return 0
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention)
    deleted = (
        db.query(SearchHistory)
        .filter(SearchHistory.user_id == user.id, SearchHistory.created_at < cutoff)
        .delete(synchronize_session=False)
    )
    if deleted:
        db.commit()
    return int(deleted)


def _to_item_response(row: SearchHistory) -> SearchHistoryItemResponse:
    return SearchHistoryItemResponse(
        id=row.id,
        user_id=row.user_id,
        query=row.query,
        category=row.category,
        project_id=row.project_id,
        scan_id=row.scan_id,
        created_at=_format_iso(row.created_at),
    )


def record_search_history(
    db: Session,
    user: User,
    payload: SearchHistoryCreateRequest,
) -> SearchHistoryItemResponse:
    sanitized = sanitize_search_query(payload.query)

    project_id = payload.project_id
    if project_id:
        if not db.query(Project.id).filter(Project.id == project_id).first():
            project_id = None

    scan_id = payload.scan_id
    if scan_id:
        if not db.query(Scan.id).filter(Scan.id == scan_id).first():
            scan_id = None

    # Deduplicate rapid consecutive identical search writes within 3 seconds
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=3)
    recent = (
        db.query(SearchHistory)
        .filter(
            SearchHistory.user_id == user.id,
            SearchHistory.query == sanitized,
            SearchHistory.category == payload.category,
            SearchHistory.created_at >= cutoff,
        )
        .order_by(SearchHistory.created_at.desc())
        .first()
    )
    if recent is not None:
        return _to_item_response(recent)

    entry = SearchHistory(
        user_id=user.id,
        query=sanitized,
        category=payload.category,
        project_id=project_id,
        scan_id=scan_id,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _to_item_response(entry)


def list_search_history(
    db: Session,
    user: User,
    *,
    q: Optional[str] = None,
    category: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 20,
) -> SearchHistoryListResponse:
    prune_expired_history_for_user(db, user)

    query = db.query(SearchHistory).filter(SearchHistory.user_id == user.id)
    if category and category.upper() != "ALL":
        query = query.filter(SearchHistory.category == category.strip())
    if q and q.strip():
        needle = f"%{q.strip()}%"
        query = query.filter(SearchHistory.query.ilike(needle))
    if date_from and date_from.strip():
        query = query.filter(SearchHistory.created_at >= _parse_date_boundary(date_from, end_of_day=False))
    if date_to and date_to.strip():
        query = query.filter(SearchHistory.created_at <= _parse_date_boundary(date_to, end_of_day=True))

    total = query.count()
    order_clause = SearchHistory.created_at.asc() if sort == "oldest" else SearchHistory.created_at.desc()
    safe_size = max(1, min(page_size, 100))
    total_pages = max(1, ceil(total / safe_size)) if total else 1
    safe_page = max(1, min(page, total_pages))

    rows = (
        query.order_by(order_clause)
        .offset((safe_page - 1) * safe_size)
        .limit(safe_size)
        .all()
    )
    return SearchHistoryListResponse(
        items=[_to_item_response(r) for r in rows],
        total=total,
        page=safe_page,
        page_size=safe_size,
        total_pages=total_pages,
        retention_days=user.search_history_retention_days,
    )


def get_search_history_entry(db: Session, user: User, history_id: str) -> SearchHistoryItemResponse:
    row = (
        db.query(SearchHistory)
        .filter(SearchHistory.id == history_id, SearchHistory.user_id == user.id)
        .first()
    )
    if not row:
        raise NotFoundError("SearchHistory", history_id)
    return _to_item_response(row)


def delete_search_history_entry(
    db: Session, user: User, history_id: str
) -> SearchHistoryDeleteResult:
    row = (
        db.query(SearchHistory)
        .filter(SearchHistory.id == history_id, SearchHistory.user_id == user.id)
        .first()
    )
    if not row:
        raise NotFoundError("SearchHistory", history_id)

    db.delete(row)
    db.add(
        AuditLog(
            user_id=user.id,
            actor=user.username,
            action="SEARCH_HISTORY_ITEM_DELETED",
            resource_type="search_history",
            resource_id=history_id,
            detail="Deleted single search history entry",
        )
    )
    db.commit()
    return SearchHistoryDeleteResult(deleted_count=1, message="Search history entry deleted.")


def clear_search_history(
    db: Session,
    user: User,
    *,
    last_days: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> SearchHistoryDeleteResult:
    query = db.query(SearchHistory).filter(SearchHistory.user_id == user.id)
    scope_desc = "all"

    if last_days is not None:
        if last_days < 1:
            raise AppBaseException(
                message="last_days must be at least 1.",
                code="VALIDATION_ERROR",
                status_code=422,
            )
        since = datetime.now(timezone.utc) - timedelta(days=last_days)
        query = query.filter(SearchHistory.created_at >= since)
        scope_desc = f"last_{last_days}_days"
    else:
        if date_from and date_from.strip():
            query = query.filter(SearchHistory.created_at >= _parse_date_boundary(date_from, end_of_day=False))
            scope_desc = "date_range"
        if date_to and date_to.strip():
            query = query.filter(SearchHistory.created_at <= _parse_date_boundary(date_to, end_of_day=True))
            scope_desc = "date_range"

    deleted = int(query.delete(synchronize_session=False))
    db.add(
        AuditLog(
            user_id=user.id,
            actor=user.username,
            action="SEARCH_HISTORY_CLEARED",
            resource_type="search_history",
            resource_id=user.id,
            detail=f"Cleared {deleted} search history entry(s) ({scope_desc})",
        )
    )
    db.commit()
    return SearchHistoryDeleteResult(
        deleted_count=deleted,
        message=f"Cleared {deleted} search history record(s).",
    )


def delete_search_history_older_than(
    db: Session, user: User, days: int
) -> SearchHistoryDeleteResult:
    if days < 1:
        raise AppBaseException(
            message="Days parameter must be at least 1.",
            code="VALIDATION_ERROR",
            status_code=422,
        )
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    deleted = int(
        db.query(SearchHistory)
        .filter(SearchHistory.user_id == user.id, SearchHistory.created_at < cutoff)
        .delete(synchronize_session=False)
    )
    db.add(
        AuditLog(
            user_id=user.id,
            actor=user.username,
            action="SEARCH_HISTORY_PRUNED",
            resource_type="search_history",
            resource_id=user.id,
            detail=f"Deleted {deleted} search history entry(s) older than {days} days",
        )
    )
    db.commit()
    return SearchHistoryDeleteResult(
        deleted_count=deleted,
        message=f"Removed {deleted} search history record(s) older than {days} days.",
    )
