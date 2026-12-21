from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Literal, Optional
from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ScopeViolationError
from app.core.permissions import assert_resource_owner, owner_filter
from app.database.models import (
    ApplicabilityAssessment,
    AuditLog,
    Finding,
    Project,
    Scan,
    ScanConfiguration,
    User,
)
from app.services.reset_service import delete_scans_and_artifacts, safe_delete_local_files
from app.jobs.queue import (
    enqueue_scan_job,
    request_job_cancellation,
    request_job_pause,
    request_job_resume,
)
from app.jobs.worker import register_ephemeral_synthetic_account
from app.privacy.redaction.redactor import redact_url
from app.scanner.browser.synthetic_auth_runner import EphemeralSyntheticAccount
from app.scanner.scope_validator import ScopePolicy, ScopeValidator, parse_domain_csv
from app.schemas.scan import (
    ScanCreateRequest,
    ScanExecutionResponse,
    ScanLogEntrySchema,
    ScanRecordResponse,
    ScanStageStepSchema,
    UrlValidateResponse,
)


def _fmt_dt(dt: datetime | None) -> str:
    if dt is None:
        return ""
    return dt.strftime("%Y-%m-%d %H:%M")


def _map_status_to_frontend(
    db_status: str,
) -> Literal["idle", "running", "paused", "completed", "cancelled", "failed"]:
    mapping: dict[
        str, Literal["idle", "running", "paused", "completed", "cancelled", "failed"]
    ] = {
        "PENDING": "idle",
        "QUEUED": "running",
        "RUNNING": "running",
        "PAUSED": "paused",
        "COMPLETED": "completed",
        "CANCELLED": "cancelled",
        "FAILED": "failed",
    }
    return mapping.get(db_status.upper(), "idle")


def to_scan_record_response(scan: Scan) -> ScanRecordResponse:
    fw: Literal["HIPAA", "GDPR", "BOTH"] = (
        scan.frameworks if scan.frameworks in {"HIPAA", "GDPR", "BOTH"} else "BOTH"  # type: ignore[assignment]
    )
    return ScanRecordResponse(
        id=scan.id,
        project_id=scan.project_id,
        parent_scan_id=scan.parent_scan_id,
        scan_type=getattr(scan, "scan_type", "INITIAL"),
        target_url=scan.target_url,
        domain=scan.domain,
        frameworks=fw,
        started_at=_fmt_dt(scan.started_at or scan.created_at),
        completed_at=_fmt_dt(scan.completed_at) or ("Failed" if scan.status == "FAILED" else "In Progress"),
        duration_seconds=scan.duration_seconds,
        status=_map_status_to_frontend(scan.status),
        hipaa_status=scan.hipaa_status,
        gdpr_status=scan.gdpr_status,
        findings_count=scan.findings_count,
        pages_crawled=scan.pages_crawled,
        total_checks=getattr(scan, "total_checks", 0),
        passed_checks=getattr(scan, "passed_checks", 0),
        failed_checks=getattr(scan, "failed_checks", 0),
        warning_checks=getattr(scan, "warning_checks", 0),
        manual_checks=getattr(scan, "manual_checks", 0),
        not_tested_checks=getattr(scan, "not_tested_checks", 0),
        not_applicable_checks=getattr(scan, "not_applicable_checks", 0),
        critical_findings=getattr(scan, "critical_findings", 0),
        high_findings=getattr(scan, "high_findings", 0),
        medium_findings=getattr(scan, "medium_findings", 0),
        low_findings=getattr(scan, "low_findings", 0),
        error_message=scan.error_message,
        is_illustrative=False,
    )


def to_scan_execution_response(scan: Scan) -> ScanExecutionResponse:
    steps_raw = json.loads(scan.steps_json or "[]")
    logs_raw = json.loads(scan.logs_json or "[]")
    elapsed = scan.duration_seconds
    if scan.started_at and scan.completed_at is None:
        started_aware = (
            scan.started_at
            if scan.started_at.tzinfo is not None
            else scan.started_at.replace(tzinfo=timezone.utc)
        )
        elapsed = max(0, int((datetime.now(timezone.utc) - started_aware).total_seconds()))

    fw: Literal["HIPAA", "GDPR", "BOTH"] = (
        scan.frameworks if scan.frameworks in {"HIPAA", "GDPR", "BOTH"} else "BOTH"  # type: ignore[assignment]
    )

    return ScanExecutionResponse(
        scan_id=scan.id,
        target_url=scan.target_url,
        frameworks=fw,
        status=_map_status_to_frontend(scan.status),
        progress_percent=scan.progress_percent,
        current_stage=scan.current_stage,
        started_at=_fmt_dt(scan.started_at or scan.created_at),
        elapsed_seconds=elapsed,
        pages_scanned=scan.pages_crawled,
        total_pages_planned=scan.total_pages_planned,
        steps=[ScanStageStepSchema(**s) for s in steps_raw],
        logs=[ScanLogEntrySchema(**log_item) for log_item in logs_raw],
        consent_summary=json.loads(scan.consent_test_summary_json or "{}"),
        security_summary=json.loads(scan.security_summary_json or "{}"),
        synthetic_auth_summary=json.loads(scan.synthetic_auth_summary_json or "{}"),
    )


def validate_url_preflight(url: str) -> UrlValidateResponse:
    settings = get_settings()
    parsed = urlsplit(url.strip())
    if not parsed.scheme or not parsed.hostname:
        return UrlValidateResponse(
            valid=False,
            domain="",
            reachable=False,
            https_enabled=False,
            tls_summary="Invalid URL",
            message="Enter a valid URL starting with https:// or http://.",
        )

    policy = ScopePolicy(
        target_url=url.strip(),
        authorization_confirmed=True,
        allowed_ports=settings.allowed_port_set,
        allow_private_ips=settings.allow_private_ip_targets,
    )
    validator = ScopeValidator(policy)
    try:
        validated = validator.validate_url(url.strip(), resolve_dns=True)
    except ScopeViolationError as exc:
        return UrlValidateResponse(
            valid=False,
            domain=parsed.hostname.lower(),
            reachable=False,
            https_enabled=parsed.scheme.lower() == "https",
            tls_summary="Blocked by scope/SSRF policy",
            message=exc.message,
        )

    is_https = validated.scheme == "https"
    return UrlValidateResponse(
        valid=True,
        domain=validated.hostname,
        reachable=True,
        https_enabled=is_https,
        tls_summary="HTTPS Scheme & DNS Validated" if is_https else "HTTP Unencrypted (HTTPS Recommended)",
        message="Target URL passed scope, DNS, and SSRF validation.",
    )


def _initial_steps(framework_mode: str, use_browser: bool, has_synthetic_auth: bool) -> list[dict[str, str]]:
    steps = [
        {
            "id": "scope",
            "label": "Target Validation",
            "description": "Validating authorization, DNS resolution, TLS, and SSRF/scope rules.",
            "status": "in_progress",
        },
        {
            "id": "http",
            "label": "HTTP & Discovery",
            "description": "Crawling authorized pages and inspecting headers, cookies, and forms.",
            "status": "pending",
        },
        {
            "id": "security",
            "label": "Security Analysis",
            "description": "Running CORS, CSRF, error leakage, and secret exposure checks.",
            "status": "pending",
        },
    ]
    if use_browser:
        steps.append(
            {
                "id": "browser",
                "label": "Browser Inspection",
                "description": "Running Playwright consent state machine and storage capture.",
                "status": "pending",
            }
        )
    if has_synthetic_auth:
        steps.append(
            {
                "id": "auth",
                "label": "Synthetic Auth",
                "description": "Running ephemeral synthetic login, logout, and isolation checks.",
                "status": "pending",
            }
        )
    steps.append(
        {
            "id": "api",
            "label": "API Discovery",
            "description": "Inspecting OpenAPI declarations when supplied.",
            "status": "pending",
        }
    )
    steps.append(
        {
            "id": "compliance",
            "label": f"Compliance Evaluation ({framework_mode.upper()})",
            "description": "Evaluating HIPAA and GDPR controls and storing redacted evidence.",
            "status": "pending",
        }
    )
    return steps


def create_scan(
    db: Session,
    payload: ScanCreateRequest,
    *,
    user: Optional[User] = None,
    user_id: Optional[str] = None,
    resolve_dns: bool = True,
    actor: str = "auditor",
    scan_type: str = "INITIAL",
) -> Scan:
    effective_user_id = user.id if user is not None else user_id
    if payload.project_id:
        proj = db.query(Project).filter(Project.id == payload.project_id).first()
        assert_resource_owner(proj, user, "Project", payload.project_id, owner_col="owner_id")
    if payload.parent_scan_id:
        parent = db.query(Scan).filter(Scan.id == payload.parent_scan_id).first()
        assert_resource_owner(parent, user, "Scan", payload.parent_scan_id)
    if payload.applicability_id:
        app_rec = (
            db.query(ApplicabilityAssessment)
            .filter(ApplicabilityAssessment.id == payload.applicability_id)
            .first()
        )
        assert_resource_owner(app_rec, user, "ApplicabilityAssessment", payload.applicability_id)

    settings = get_settings()
    policy = ScopePolicy(
        target_url=payload.target_url.strip(),
        authorization_confirmed=payload.authorization_confirmed,
        authorized_domains=parse_domain_csv(payload.authorized_target_domains),
        approved_third_party_domains=parse_domain_csv(payload.approved_third_party_domains),
        allowed_ports=settings.allowed_port_set,
        allow_private_ips=settings.allow_private_ip_targets,
        max_pages=min(payload.max_pages, settings.max_crawl_pages),
        max_depth=min(payload.max_depth, settings.max_crawl_depth),
        request_timeout_ms=payload.request_timeout_ms,
    )
    validator = ScopeValidator(policy)
    validator.require_authorization()
    validated = validator.validate_url(payload.target_url.strip(), resolve_dns=resolve_dns)

    has_synth = bool(
        payload.modules.synthetic_auth_testing
        and payload.synthetic_account
        and payload.synthetic_account.login_url
        and payload.synthetic_account.username
        and payload.synthetic_account.password
    )

    fw_map = {"hipaa": "HIPAA", "gdpr": "GDPR", "both": "BOTH"}
    frameworks = fw_map[payload.framework_mode]
    steps = _initial_steps(payload.framework_mode, payload.modules.browser_inspection, has_synth)

    scan = Scan(
        user_id=effective_user_id,
        project_id=payload.project_id,
        parent_scan_id=payload.parent_scan_id,
        applicability_id=payload.applicability_id,
        scan_type=scan_type,
        target_url=redact_url(validated.url),
        domain=validated.hostname,
        frameworks=frameworks,
        status="PENDING",
        current_stage="Queued",
        progress_percent=0,
        hipaa_status="NOT_APPLICABLE",
        gdpr_status="NOT_APPLICABLE",
        total_pages_planned=policy.max_pages,
        steps_json=json.dumps(steps),
        logs_json=json.dumps([]),
    )
    db.add(scan)
    db.flush()

    cfg = ScanConfiguration(
        scan_id=scan.id,
        authorization_confirmed=payload.authorization_confirmed,
        authorized_target_domains=payload.authorized_target_domains or validated.hostname,
        approved_third_party_domains=payload.approved_third_party_domains,
        max_pages=policy.max_pages,
        max_depth=policy.max_depth,
        request_timeout_ms=policy.request_timeout_ms,
        framework_mode=payload.framework_mode,
        modules_json=payload.modules.model_dump_json(by_alias=True),
        privacy_safeguards_json=payload.privacy_safeguards.model_dump_json(by_alias=True),
        openapi_spec_raw=payload.openapi_spec_raw,
    )
    db.add(cfg)
    db.add(
        AuditLog(
            user_id=effective_user_id,
            actor=actor,
            action="SCAN_CREATED",
            resource_type="scan",
            resource_id=scan.id,
            detail=f"Created scan for {validated.hostname} ({frameworks})",
        )
    )
    db.commit()
    enqueue_scan_job(db, scan)

    # Register synthetic credentials strictly in volatile memory (never written to DB)
    if has_synth and payload.synthetic_account is not None:
        sa = payload.synthetic_account
        register_ephemeral_synthetic_account(
            scan.id,
            EphemeralSyntheticAccount(
                login_url=sa.login_url,
                username_field=sa.username_field,
                password_field=sa.password_field,
                username=sa.username,
                password=sa.password,
                logout_url=sa.logout_url,
                profile_url=sa.profile_url,
                cross_account_resource_url=sa.cross_account_resource_url,
                dsar_export_url=sa.dsar_export_url,
            ),
        )

    db.refresh(scan)
    return scan


def create_retest_scan(
    db: Session,
    baseline_scan_id: str,
    *,
    user: Optional[User] = None,
    resolve_dns: bool = True,
    actor: str = "auditor",
) -> Scan:
    baseline = db.query(Scan).filter(Scan.id == baseline_scan_id).first()
    assert_resource_owner(baseline, user, "Scan", baseline_scan_id)
    assert baseline is not None and baseline.configuration is not None

    cfg = baseline.configuration
    modules = json.loads(cfg.modules_json or "{}")
    safeguards = json.loads(cfg.privacy_safeguards_json or "{}")

    payload = ScanCreateRequest(
        projectId=baseline.project_id,
        parentScanId=baseline.id,
        applicabilityId=baseline.applicability_id,
        targetUrl=baseline.target_url,
        authorizationConfirmed=cfg.authorization_confirmed,
        authorizedTargetDomains=cfg.authorized_target_domains,
        approvedThirdPartyDomains=cfg.approved_third_party_domains,
        maxPages=cfg.max_pages,
        maxDepth=cfg.max_depth,
        requestTimeoutMs=cfg.request_timeout_ms,
        frameworkMode=cfg.framework_mode,  # type: ignore[arg-type]
        modules=modules,
        privacySafeguards=safeguards,
        openapiSpecRaw=cfg.openapi_spec_raw,
    )
    return create_scan(db, payload, user=user, resolve_dns=resolve_dns, actor=actor, scan_type="RETEST")


def compare_scans(
    db: Session,
    baseline_id: str,
    current_id: str,
    *,
    user: Optional[User] = None,
) -> dict[str, Any]:
    base_scan = db.query(Scan).filter(Scan.id == baseline_id).first()
    assert_resource_owner(base_scan, user, "Scan", baseline_id)
    curr_scan = db.query(Scan).filter(Scan.id == current_id).first()
    assert_resource_owner(curr_scan, user, "Scan", current_id)
    assert base_scan is not None and curr_scan is not None

    base_findings = {
        f.control_id: f for f in db.query(Finding).filter(Finding.scan_id == baseline_id).all()
    }
    curr_findings = {
        f.control_id: f for f in db.query(Finding).filter(Finding.scan_id == current_id).all()
    }

    resolved: list[dict[str, str]] = []
    recurring: list[dict[str, str]] = []
    new_findings: list[dict[str, str]] = []

    for cid, bf in base_findings.items():
        if cid not in curr_findings:
            resolved.append(
                {
                    "controlId": cid,
                    "framework": bf.framework,
                    "title": bf.title,
                    "severity": bf.severity,
                    "previousFindingId": bf.id,
                }
            )
        else:
            cf = curr_findings[cid]
            recurring.append(
                {
                    "controlId": cid,
                    "framework": cf.framework,
                    "title": cf.title,
                    "severity": cf.severity,
                    "findingId": cf.id,
                }
            )

    for cid, cf in curr_findings.items():
        if cid not in base_findings:
            new_findings.append(
                {
                    "controlId": cid,
                    "framework": cf.framework,
                    "title": cf.title,
                    "severity": cf.severity,
                    "findingId": cf.id,
                }
            )

    return {
        "baselineScanId": base_scan.id,
        "currentScanId": curr_scan.id,
        "baselineDomain": base_scan.domain,
        "currentDomain": curr_scan.domain,
        "resolvedCount": len(resolved),
        "recurringCount": len(recurring),
        "newCount": len(new_findings),
        "resolved": resolved,
        "recurring": recurring,
        "newFindings": new_findings,
    }


def list_scans(
    db: Session,
    *,
    user: Optional[User] = None,
    project_id: str | None = None,
    status: str | None = None,
    framework: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    search: str | None = None,
) -> list[ScanRecordResponse]:
    q = db.query(Scan).filter(*owner_filter(Scan, user))
    if project_id and project_id != "ALL":
        q = q.filter(Scan.project_id == project_id)
    if framework and framework != "ALL":
        q = q.filter(Scan.frameworks == framework.upper())
    if date_from:
        try:
            q = q.filter(Scan.created_at >= datetime.fromisoformat(date_from))
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            if len(date_to.strip()) == 10:
                dt_to = dt_to.replace(hour=23, minute=59, second=59)
            q = q.filter(Scan.created_at <= dt_to)
        except ValueError:
            pass
    rows = q.order_by(Scan.created_at.desc()).all()
    mapped = [to_scan_record_response(r) for r in rows]
    if status and status != "ALL":
        mapped = [m for m in mapped if m.status == status.lower()]
    if search and search.strip():
        needle = search.strip().lower()
        mapped = [
            m
            for m in mapped
            if needle in m.id.lower()
            or needle in m.domain.lower()
            or needle in m.target_url.lower()
        ]
    return mapped


def get_scan(db: Session, scan_id: str, *, user: Optional[User] = None) -> ScanExecutionResponse:
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    assert_resource_owner(scan, user, "Scan", scan_id)
    assert scan is not None
    return to_scan_execution_response(scan)


def pause_scan(db: Session, scan_id: str, *, user: Optional[User] = None) -> ScanExecutionResponse:
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    assert_resource_owner(scan, user, "Scan", scan_id)
    scan = request_job_pause(db, scan_id)
    return to_scan_execution_response(scan)


def resume_scan(db: Session, scan_id: str, *, user: Optional[User] = None) -> ScanExecutionResponse:
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    assert_resource_owner(scan, user, "Scan", scan_id)
    scan = request_job_resume(db, scan_id)
    return to_scan_execution_response(scan)


def cancel_scan(db: Session, scan_id: str, *, user: Optional[User] = None) -> ScanExecutionResponse:
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    assert_resource_owner(scan, user, "Scan", scan_id)
    scan = request_job_cancellation(db, scan_id)
    return to_scan_execution_response(scan)


def delete_scan(db: Session, scan_id: str, *, user: Optional[User] = None) -> dict[str, int]:
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    assert_resource_owner(scan, user, "Scan", scan_id)
    res = delete_scans_and_artifacts(db, [scan_id], user=user)
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=user.username if user else "auditor",
            action="SCAN_DELETED",
            resource_type="scan",
            resource_id=scan_id,
            detail=f"Deleted scan {scan_id} and associated findings, evidence, alerts, and reports",
        )
    )
    db.commit()
    files_removed, _ = safe_delete_local_files(res.get("_files", []), res.get("_dirs", []))  # type: ignore[arg-type]
    return {
        "scans_deleted": int(res["scans"]),
        "findings_deleted": int(res["findings"]),
        "evidence_deleted": int(res["evidence"]),
        "reports_deleted": int(res["reports"]),
        "alerts_deleted": int(res["alerts"]),
        "files_removed": files_removed,
    }


def delete_all_scans(db: Session, *, user: Optional[User] = None) -> dict[str, int]:
    scan_ids = [r[0] for r in db.query(Scan.id).filter(*owner_filter(Scan, user)).all()]
    res = delete_scans_and_artifacts(db, scan_ids, user=user)
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=user.username if user else "auditor",
            action="ALL_SCANS_DELETED",
            resource_type="scan",
            resource_id=user.id if user else "",
            detail=f"Deleted {res['scans']} scan(s) for current user",
        )
    )
    db.commit()
    files_removed, _ = safe_delete_local_files(res.get("_files", []), res.get("_dirs", []))  # type: ignore[arg-type]
    return {
        "scans_deleted": int(res["scans"]),
        "findings_deleted": int(res["findings"]),
        "evidence_deleted": int(res["evidence"]),
        "reports_deleted": int(res["reports"]),
        "alerts_deleted": int(res["alerts"]),
        "files_removed": files_removed,
    }
