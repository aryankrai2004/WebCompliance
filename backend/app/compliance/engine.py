from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Literal

from sqlalchemy.orm import Session

from app.compliance.control_registry import CheckOutcome, RegisteredControl, sync_controls_to_db
from app.compliance.gdpr.controls import GDPR_CONTROLS
from app.compliance.hipaa.controls import HIPAA_CONTROLS
from app.core.config import get_settings
from app.database.models import (
    AssessmentResult,
    ConsentTestResult,
    Evidence,
    Finding,
    FindingHistory,
    GdprTrackerObservation,
    Scan,
)
from app.privacy.redaction.redactor import redact_text, redact_url
from app.privacy.storage.local_storage import resolve_safe_local_path
from app.scanner.orchestrator import ScanCrawlContext
from app.services import alert_service, notification_service

ALL_CONTROLS: list[RegisteredControl] = [*HIPAA_CONTROLS, *GDPR_CONTROLS]


def _severity_label(raw: str) -> str:
    mapping = {
        "CRITICAL": "Critical",
        "HIGH": "High",
        "MEDIUM": "Medium",
        "LOW": "Low",
        "INFORMATIONAL": "Low",
        "Critical": "Critical",
        "High": "High",
        "Medium": "Medium",
        "Low": "Low",
    }
    return mapping.get(raw, "Medium")


def _framework_overall_status(outcomes: list[CheckOutcome]) -> str:
    if not outcomes:
        return "NOT_APPLICABLE"
    statuses = {o.status for o in outcomes}
    if "FAIL" in statuses or "ERROR" in statuses:
        return "FAIL"
    if "WARNING" in statuses or "NEEDS_REVIEW" in statuses:
        return "WARNING"
    if "MANUAL_REVIEW" in statuses and "PASS" not in statuses:
        return "MANUAL_REVIEW"
    if "MANUAL_REVIEW" in statuses:
        return "WARNING"
    if "PASS" in statuses:
        return "PASS"
    return "NOT_APPLICABLE"


def _classify_tracker_category(domain: str) -> str:
    low = domain.lower()
    if any(k in low for k in ("analytics", "metric", "gtag", "google-analytics", "segment", "mixpanel")):
        return "Analytics"
    if any(k in low for k in ("ads", "doubleclick", "pixel", "adreach", "facebook", "bing")):
        return "Advertising"
    if any(k in low for k in ("chat", "intercom", "zendesk", "support")):
        return "Support Widget"
    if any(k in low for k in ("stripe", "paypal", "pay")):
        return "Payment"
    return "CDN / Fonts"


@dataclass
class EngineEvaluationSummary:
    hipaa_status: str
    gdpr_status: str
    findings_created: int
    controls_evaluated: int


def evaluate_and_persist_scan(
    db: Session,
    scan: Scan,
    ctx: ScanCrawlContext,
    framework_mode: Literal["hipaa", "gdpr", "both"],
) -> EngineEvaluationSummary:
    """Execute applicable HIPAA & GDPR rules against ScanCrawlContext and persist results and artifacts."""
    settings = get_settings()
    sync_controls_to_db(db, ALL_CONTROLS)

    include_hipaa = framework_mode in {"hipaa", "both"}
    include_gdpr = framework_mode in {"gdpr", "both"}

    hipaa_outcomes: list[CheckOutcome] = []
    gdpr_outcomes: list[CheckOutcome] = []
    created_findings: list[Finding] = []
    passed_cnt = 0
    failed_cnt = 0
    warning_cnt = 0
    manual_cnt = 0
    not_tested_cnt = 0
    not_applicable_cnt = 0
    findings_created = 0

    # Index previous scan findings if this is a retest
    prev_findings_by_ctrl: dict[str, Finding] = {}
    if scan.parent_scan_id:
        for pf in db.query(Finding).filter(Finding.scan_id == scan.parent_scan_id).all():
            prev_findings_by_ctrl[pf.control_id] = pf

    for ctrl in ALL_CONTROLS:
        is_applicable = (ctrl.framework == "HIPAA" and include_hipaa) or (
            ctrl.framework == "GDPR" and include_gdpr
        )
        if not is_applicable:
            db.add(
                AssessmentResult(
                    scan_id=scan.id,
                    control_id=ctrl.id,
                    framework=ctrl.framework,
                    status="NOT_APPLICABLE",
                    confidence="High",
                    manual_verification_required=False,
                    affected_url=redact_url(scan.target_url),
                    methodology="Scope Filter",
                    expected_result=ctrl.expected_result,
                    actual_result="Framework excluded from selected scan scope.",
                    evidence_summary="Framework excluded from selected scan scope.",
                    remediation="",
                    retest_status="NOT_APPLICABLE",
                )
            )
            not_applicable_cnt += 1
            continue

        try:
            outcome = ctrl.evaluator(ctx)
        except Exception as exc:
            outcome = CheckOutcome(
                control_id=ctrl.id,
                status="ERROR",
                confidence="Low",
                affected_url=redact_url(scan.target_url),
                methodology=ctrl.assessment_method,
                expected_result=ctrl.expected_result,
                actual_result=f"Execution error: {redact_text(str(exc), 200)}",
                evidence_summary=f"Check execution error: {redact_text(str(exc), 300)}",
                remediation=ctrl.remediation_guidance,
                manual_verification_required=True,
            )

        if outcome.status == "PASS":
            passed_cnt += 1
        elif outcome.status in {"FAIL", "ERROR"}:
            failed_cnt += 1
        elif outcome.status in {"WARNING", "NEEDS_REVIEW"}:
            warning_cnt += 1
        elif outcome.status == "MANUAL_REVIEW":
            manual_cnt += 1
        elif outcome.status == "NOT_TESTED":
            not_tested_cnt += 1
        else:
            not_applicable_cnt += 1

        if ctrl.framework == "HIPAA":
            hipaa_outcomes.append(outcome)
        else:
            gdpr_outcomes.append(outcome)

        redacted_evidence = redact_text(outcome.evidence_summary)
        redacted_url = redact_url(outcome.affected_url or scan.target_url)

        retest_state = "INITIAL"
        if scan.parent_scan_id:
            prev_f = prev_findings_by_ctrl.get(ctrl.id)
            if prev_f is not None and outcome.status == "PASS":
                retest_state = "RESOLVED"
            elif prev_f is not None and outcome.status in {"FAIL", "WARNING", "ERROR"}:
                retest_state = "RECURRING"
            elif prev_f is None and outcome.status in {"FAIL", "WARNING", "ERROR"}:
                retest_state = "NEW"
            else:
                retest_state = "UNCHANGED"

        db.add(
            AssessmentResult(
                scan_id=scan.id,
                control_id=ctrl.id,
                framework=ctrl.framework,
                status=outcome.status,
                confidence=outcome.confidence,
                manual_verification_required=outcome.manual_verification_required,
                affected_url=redacted_url,
                methodology=outcome.methodology or ctrl.assessment_method,
                expected_result=outcome.expected_result or ctrl.expected_result,
                actual_result=redact_text(outcome.actual_result or redacted_evidence, 500),
                evidence_summary=redacted_evidence,
                remediation=outcome.remediation,
                retest_status=retest_state,
            )
        )

        # Persist redacted Evidence JSON artifact on local disk + DB row
        ev_payload = {
            "scanId": scan.id,
            "controlId": ctrl.id,
            "framework": ctrl.framework,
            "reference": ctrl.reference,
            "status": outcome.status,
            "affectedUrl": redacted_url,
            "methodology": outcome.methodology,
            "expectedResult": outcome.expected_result or ctrl.expected_result,
            "actualResult": redact_text(outcome.actual_result or redacted_evidence, 500),
            "redactedSummary": redacted_evidence,
        }
        ev_json = json.dumps(ev_payload, indent=2)
        digest = hashlib.sha256(ev_json.encode("utf-8")).hexdigest()
        ev_path = resolve_safe_local_path(
            settings.resolved_evidence_dir, scan.id, f"{ctrl.id}.json"
        )
        ev_path.write_text(ev_json, encoding="utf-8")

        ev = Evidence(
            user_id=scan.user_id,
            scan_id=scan.id,
            control_id=ctrl.id,
            evidence_type=f"{ctrl.framework.lower()}_check",
            affected_url=redacted_url,
            redacted_summary=redacted_evidence,
            file_path=str(ev_path),
            sha256_digest=digest,
        )
        db.add(ev)
        db.flush()

        # Generate traceable Finding for FAIL, WARNING, ERROR, NEEDS_REVIEW, or MANUAL_REVIEW
        if outcome.status in {"FAIL", "WARNING", "ERROR", "NEEDS_REVIEW", "MANUAL_REVIEW"}:
            sev = _severity_label(outcome.severity_override or ctrl.default_severity)
            if outcome.status == "MANUAL_REVIEW" and sev == "Critical":
                sev = "Medium"

            prev_finding = prev_findings_by_ctrl.get(ctrl.id)
            finding = Finding(
                user_id=scan.user_id,
                project_id=scan.project_id,
                scan_id=scan.id,
                control_id=ctrl.id,
                framework=ctrl.framework,
                title=ctrl.title,
                description=ctrl.description,
                affected_url=redacted_url,
                control_reference=ctrl.reference,
                severity=sev,
                confidence=outcome.confidence,
                assessment_status=outcome.status,
                lifecycle_status="In Review" if outcome.status == "MANUAL_REVIEW" else "Open",
                retest_status=retest_state,
                previous_finding_id=prev_finding.id if prev_finding else None,
                manual_review_required=outcome.manual_verification_required,
                technical_explanation=outcome.technical_explanation or redacted_evidence,
                impact=outcome.impact or "Requires review against regulatory safeguard expectations.",
                evidence_summary=redacted_evidence,
                remediation=outcome.remediation,
            )
            db.add(finding)
            db.flush()
            created_findings.append(finding)
            ev.finding_id = finding.id
            db.add(
                FindingHistory(
                    finding_id=finding.id,
                    actor="compliance-engine",
                    event_type="DETECTED",
                    previous_value="",
                    new_value=finding.lifecycle_status,
                    notes=f"Detected during scan {scan.id} ({retest_state}).",
                )
            )
            findings_created += 1

    # Persist Consent Test Result & Tracker Observations when GDPR is included
    if include_gdpr:
        br = ctx.browser_result
        if br is not None:
            db.add(
                ConsentTestResult(
                    scan_id=scan.id,
                    executed=br.executed,
                    banner_detected=br.cookie_banner_visible,
                    reject_button_detected=br.reject_button_visible,
                    accept_button_detected=br.accept_button_visible,
                    withdrawal_control_detected=br.withdrawal_control_visible,
                    initial_cookies_count=len(br.pre_consent_cookies),
                    initial_storage_keys_count=len(br.local_storage_keys) + len(br.session_storage_keys),
                    pre_consent_third_party_count=len(br.third_party_request_domains),
                    post_reject_cookies_count=br.post_reject_cookies_count,
                    post_reject_third_party_count=len(br.post_reject_third_party_domains)
                    if br.post_reject_cookies_count is not None
                    else None,
                    post_accept_cookies_count=br.post_accept_cookies_count,
                    post_accept_third_party_count=len(br.post_accept_third_party_domains)
                    if br.post_accept_cookies_count is not None
                    else None,
                    post_withdraw_cookies_count=br.post_withdraw_cookies_count,
                    persisted_after_reload=br.persisted_after_reload,
                    details_json=json.dumps(
                        {
                            "localStorageKeys": br.local_storage_keys,
                            "sessionStorageKeys": br.session_storage_keys,
                            "preConsentDomains": br.third_party_request_domains,
                            "postRejectDomains": br.post_reject_third_party_domains,
                            "postAcceptDomains": br.post_accept_third_party_domains,
                        }
                    ),
                )
            )
            scan.consent_test_summary_json = json.dumps(
                {
                    "executed": br.executed,
                    "bannerDetected": br.cookie_banner_visible,
                    "rejectButtonDetected": br.reject_button_visible,
                    "acceptButtonDetected": br.accept_button_visible,
                    "withdrawalControlDetected": br.withdrawal_control_visible,
                    "preConsentCookies": len(br.pre_consent_cookies),
                    "storageKeys": len(br.local_storage_keys) + len(br.session_storage_keys),
                    "postRejectCookies": br.post_reject_cookies_count,
                    "persistedAfterReload": br.persisted_after_reload,
                }
            )

        observed_domains = {dom for d in ctx.discoveries for dom in d.external_domains}
        pre_consent_domains = set(br.third_party_request_domains if br else [])
        post_reject_domains = set(br.post_reject_third_party_domains if br else [])
        pre_cookies_count = len(br.pre_consent_cookies) if br else 0
        transfer_disclosed = any(
            d.gdpr_disclosure_signals.get("international_transfer", False) for d in ctx.discoveries
        )
        for dom in sorted(observed_domains | pre_consent_domains):
            fired_pre = dom in pre_consent_domains
            blocked_on_reject = (
                (dom not in post_reject_domains)
                if (br and br.post_reject_cookies_count is not None)
                else None
            )
            cat = _classify_tracker_category(dom)
            trk_status = (
                "FAIL"
                if (fired_pre and cat in {"Analytics", "Advertising"}) or blocked_on_reject is False
                else ("WARNING" if not transfer_disclosed else "PASS")
            )
            db.add(
                GdprTrackerObservation(
                    scan_id=scan.id,
                    vendor_name=dom,
                    domain=dom,
                    category=cat,
                    storage_type="Network/Cookie",
                    loaded_pre_consent=fired_pre,
                    post_reject_blocked=blocked_on_reject,
                    cookies_set_count=pre_cookies_count if fired_pre else 0,
                    transfer_region="Unverified (Verify Vendor Jurisdiction)",
                    jurisdiction_status="DISCLOSED_UNVERIFIED" if transfer_disclosed else "UNVERIFIED",
                    transfer_disclosure_found=transfer_disclosed,
                    status=trk_status,
                )
            )

    # Persist sanitized security & synthetic auth summaries on Scan
    if ctx.security_summary is not None:
        sec = ctx.security_summary
        scan.security_summary_json = json.dumps(
            {
                "corsMisconfigurations": sec.cors_misconfigurations,
                "weakCspDirectives": sec.weak_csp_directives,
                "headerInconsistencies": sec.header_inconsistencies,
                "missingPermissionsPolicy": sec.missing_permissions_policy,
                "errorLeakageCount": len(sec.error_leakage_urls),
                "exposedSecretsCount": len(sec.exposed_secrets_indicators),
                "csrfMissingFormsCount": len(sec.csrf_missing_forms),
                "activeProbesExecuted": sec.active_probes_executed,
                "tlsProtocol": ctx.tls_result.protocol_version if ctx.tls_result else "",
                "tlsCipher": ctx.tls_result.cipher_name if ctx.tls_result else "",
                "tlsDaysRemaining": ctx.tls_result.days_until_expiry if ctx.tls_result else None,
            }
        )

    if ctx.synthetic_auth_result is not None:
        sar = ctx.synthetic_auth_result
        scan.synthetic_auth_summary_json = json.dumps(
            {
                "executed": sar.executed,
                "loginSucceeded": sar.login_succeeded,
                "sessionRotatedOnLogin": sar.session_rotated_on_login,
                "logoutInvalidatedSession": sar.logout_invalidated_session,
                "profileAccessible": sar.profile_accessible,
                "crossAccountIsolationPassed": sar.cross_account_isolation_passed,
                "dsarExportAccessible": sar.dsar_export_accessible,
                "notes": sar.notes,
                "error": sar.error,
            }
        )

    hipaa_status = _framework_overall_status(hipaa_outcomes) if include_hipaa else "NOT_APPLICABLE"
    gdpr_status = _framework_overall_status(gdpr_outcomes) if include_gdpr else "NOT_APPLICABLE"

    scan.hipaa_status = hipaa_status
    scan.gdpr_status = gdpr_status
    scan.findings_count = findings_created
    scan.total_checks = passed_cnt + failed_cnt + warning_cnt + manual_cnt + not_tested_cnt
    scan.passed_checks = passed_cnt
    scan.failed_checks = failed_cnt
    scan.warning_checks = warning_cnt
    scan.manual_checks = manual_cnt
    scan.not_tested_checks = not_tested_cnt
    scan.not_applicable_checks = not_applicable_cnt
    scan.critical_findings = sum(1 for f in created_findings if f.severity == "Critical")
    scan.high_findings = sum(1 for f in created_findings if f.severity == "High")
    scan.medium_findings = sum(1 for f in created_findings if f.severity == "Medium")
    scan.low_findings = sum(1 for f in created_findings if f.severity == "Low")

    alerts_generated = alert_service.generate_alerts_for_completed_scan(db, scan, created_findings)
    if scan.critical_findings > 0:
        notification_service.create_notification(
            db,
            user_id=scan.user_id,
            notification_type="CRITICAL_FINDING",
            title=f"{scan.critical_findings} Critical Finding(s) on {scan.domain}",
            message=f"Assessment {scan.id} detected {scan.critical_findings} Critical and {scan.high_findings} High issues ({alerts_generated} alert(s) triggered).",
            severity="Critical",
            project_id=scan.project_id,
            scan_id=scan.id,
            related_url=f"/findings?scanId={scan.id}",
        )
    elif scan.high_findings > 0:
        notification_service.create_notification(
            db,
            user_id=scan.user_id,
            notification_type="HIGH_FINDING",
            title=f"{scan.high_findings} High-Severity Finding(s) on {scan.domain}",
            message=f"Assessment {scan.id} detected {scan.high_findings} High-severity issue(s) ({alerts_generated} alert(s) triggered).",
            severity="High",
            project_id=scan.project_id,
            scan_id=scan.id,
            related_url=f"/findings?scanId={scan.id}",
        )

    db.commit()

    return EngineEvaluationSummary(
        hipaa_status=hipaa_status,
        gdpr_status=gdpr_status,
        findings_created=findings_created,
        controls_evaluated=len(hipaa_outcomes) + len(gdpr_outcomes),
    )
