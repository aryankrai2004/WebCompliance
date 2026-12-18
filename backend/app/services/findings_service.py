from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.database.models import AuditLog, Evidence, Finding, FindingHistory, ReviewerComment
from app.schemas.compliance import FindingResponse


def to_finding_response(f: Finding) -> FindingResponse:
    return FindingResponse(
        id=f.id,
        scan_id=f.scan_id,
        framework=f.framework,  # type: ignore[arg-type]
        title=f.title,
        description=f.description,
        affected_url=f.affected_url,
        control_reference=f.control_reference,
        severity=f.severity,  # type: ignore[arg-type]
        confidence=f.confidence,  # type: ignore[arg-type]
        assessment_status=f.assessment_status,
        lifecycle_status=f.lifecycle_status,  # type: ignore[arg-type]
        retest_status=f.retest_status,
        manual_review_required=f.manual_review_required,
        evidence_summary=f.evidence_summary,
        remediation=f.remediation,
        detected_at=f.detected_at.strftime("%Y-%m-%d %H:%M"),
        is_illustrative=False,
    )


def list_findings(
    db: Session,
    *,
    scan_id: Optional[str] = None,
    framework: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
) -> list[FindingResponse]:
    q = db.query(Finding)
    if scan_id:
        q = q.filter(Finding.scan_id == scan_id)
    if framework:
        q = q.filter(Finding.framework == framework.upper())
    if severity:
        q = q.filter(Finding.severity == severity)
    if status:
        q = q.filter(Finding.assessment_status == status.upper())

    rows = q.order_by(Finding.detected_at.desc()).all()
    if search:
        term = search.strip().lower()
        rows = [
            r
            for r in rows
            if term in r.id.lower()
            or term in r.scan_id.lower()
            or term in r.title.lower()
            or term in r.affected_url.lower()
            or term in r.control_reference.lower()
        ]
    return [to_finding_response(r) for r in rows]


def get_finding(db: Session, finding_id: str) -> FindingResponse:
    row = db.query(Finding).filter(Finding.id == finding_id).first()
    if not row:
        raise NotFoundError("Finding", finding_id)
    return to_finding_response(row)


def update_finding_status(
    db: Session,
    finding_id: str,
    lifecycle_status: str,
    actor: str = "auditor",
) -> FindingResponse:
    row = db.query(Finding).filter(Finding.id == finding_id).first()
    if not row:
        raise NotFoundError("Finding", finding_id)
    prev = row.lifecycle_status
    row.lifecycle_status = lifecycle_status
    db.add(
        FindingHistory(
            finding_id=row.id,
            actor=actor,
            event_type="STATUS_CHANGED",
            previous_value=prev,
            new_value=lifecycle_status,
            notes=f"Review status updated from {prev} to {lifecycle_status}.",
        )
    )
    db.add(
        AuditLog(
            actor=actor,
            action="FINDING_STATUS_UPDATED",
            resource_type="finding",
            resource_id=row.id,
            detail=f"{row.id}: {prev} -> {lifecycle_status}",
        )
    )
    db.commit()
    db.refresh(row)
    return to_finding_response(row)


def list_reviewer_comments(db: Session, finding_id: str) -> list[dict[str, str]]:
    row = db.query(Finding).filter(Finding.id == finding_id).first()
    if not row:
        raise NotFoundError("Finding", finding_id)
    comments = (
        db.query(ReviewerComment)
        .filter(ReviewerComment.finding_id == finding_id)
        .order_by(ReviewerComment.created_at.asc())
        .all()
    )
    return [
        {
            "id": c.id,
            "findingId": c.finding_id,
            "authorName": c.author_name,
            "comment": c.comment,
            "createdAt": c.created_at.strftime("%Y-%m-%d %H:%M"),
        }
        for c in comments
    ]


def add_reviewer_comment(
    db: Session,
    finding_id: str,
    author_name: str,
    comment: str,
) -> dict[str, str]:
    row = db.query(Finding).filter(Finding.id == finding_id).first()
    if not row:
        raise NotFoundError("Finding", finding_id)
    entry = ReviewerComment(finding_id=finding_id, author_name=author_name, comment=comment)
    db.add(entry)
    db.add(
        FindingHistory(
            finding_id=finding_id,
            actor=author_name,
            event_type="COMMENT_ADDED",
            previous_value="",
            new_value="",
            notes=comment[:200],
        )
    )
    db.commit()
    db.refresh(entry)
    return {
        "id": entry.id,
        "findingId": entry.finding_id,
        "authorName": entry.author_name,
        "comment": entry.comment,
        "createdAt": entry.created_at.strftime("%Y-%m-%d %H:%M"),
    }


def list_finding_history(db: Session, finding_id: str) -> list[dict[str, str]]:
    row = db.query(Finding).filter(Finding.id == finding_id).first()
    if not row:
        raise NotFoundError("Finding", finding_id)
    items = (
        db.query(FindingHistory)
        .filter(FindingHistory.finding_id == finding_id)
        .order_by(FindingHistory.timestamp.desc())
        .all()
    )
    return [
        {
            "id": h.id,
            "findingId": h.finding_id,
            "actor": h.actor,
            "eventType": h.event_type,
            "previousValue": h.previous_value,
            "newValue": h.new_value,
            "notes": h.notes,
            "timestamp": h.timestamp.strftime("%Y-%m-%d %H:%M"),
        }
        for h in items
    ]


def list_finding_evidence(db: Session, finding_id: str) -> list[dict[str, str]]:
    row = db.query(Finding).filter(Finding.id == finding_id).first()
    if not row:
        raise NotFoundError("Finding", finding_id)
    evidences = db.query(Evidence).filter(Evidence.finding_id == finding_id).all()
    return [
        {
            "id": e.id,
            "scanId": e.scan_id,
            "controlId": e.control_id,
            "evidenceType": e.evidence_type,
            "affectedUrl": e.affected_url,
            "redactedSummary": e.redacted_summary,
            "filePath": e.file_path or "",
            "sha256Digest": e.sha256_digest,
        }
        for e in evidences
    ]
