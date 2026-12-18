from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from sqlalchemy.orm import Session

from app.database.models import ComplianceControl
from app.scanner.orchestrator import ScanCrawlContext


@dataclass
class CheckOutcome:
    control_id: str
    status: str  # PASS|FAIL|WARNING|NEEDS_REVIEW|MANUAL_REVIEW|NOT_TESTED|NOT_APPLICABLE|ERROR
    confidence: str  # High | Medium | Low
    affected_url: str
    evidence_summary: str
    remediation: str
    manual_verification_required: bool
    methodology: str = "Automated Indicator Check"
    expected_result: str = ""
    actual_result: str = ""
    severity_override: str | None = None
    technical_explanation: str = ""
    impact: str = ""


@dataclass(frozen=True)
class RegisteredControl:
    id: str
    framework: str  # HIPAA | GDPR
    category: str
    safeguard_type: str
    title: str
    description: str
    reference: str
    specification_type: str  # Required | Addressable | N/A
    applicability_conditions: str
    default_severity: str  # Critical | High | Medium | Low
    assessment_method: str  # AUTOMATED | HYBRID | MANUAL
    automation_level: str  # AUTOMATED | SEMI_AUTOMATED | MANUAL
    expected_result: str
    evidence_requirements: str
    remediation_guidance: str
    reviewer_requirements: str
    manual_review_required: bool
    evaluator: Callable[[ScanCrawlContext], CheckOutcome]
    version: str = "2.0.0"
    review_date: str = "2026-12-18"


def sync_controls_to_db(db: Session, controls: list[RegisteredControl]) -> None:
    """Upsert registered compliance controls into SQLite compliance_controls table."""
    existing = {c.id: c for c in db.query(ComplianceControl).all()}
    for ctrl in controls:
        row = existing.get(ctrl.id)
        if row is None:
            row = ComplianceControl(
                id=ctrl.id,
                framework=ctrl.framework,
                category=ctrl.category,
                safeguard_type=ctrl.safeguard_type,
                title=ctrl.title,
                description=ctrl.description,
                reference=ctrl.reference,
                specification_type=ctrl.specification_type,
                applicability_conditions=ctrl.applicability_conditions,
                default_severity=ctrl.default_severity,
                assessment_method=ctrl.assessment_method,
                automation_level=ctrl.automation_level,
                expected_result=ctrl.expected_result,
                evidence_requirements=ctrl.evidence_requirements,
                remediation_guidance=ctrl.remediation_guidance,
                reviewer_requirements=ctrl.reviewer_requirements,
                manual_review_required=ctrl.manual_review_required,
                version=ctrl.version,
                review_date=ctrl.review_date,
            )
            db.add(row)
        else:
            row.framework = ctrl.framework
            row.category = ctrl.category
            row.safeguard_type = ctrl.safeguard_type
            row.title = ctrl.title
            row.description = ctrl.description
            row.reference = ctrl.reference
            row.specification_type = ctrl.specification_type
            row.applicability_conditions = ctrl.applicability_conditions
            row.default_severity = ctrl.default_severity
            row.assessment_method = ctrl.assessment_method
            row.automation_level = ctrl.automation_level
            row.expected_result = ctrl.expected_result
            row.evidence_requirements = ctrl.evidence_requirements
            row.remediation_guidance = ctrl.remediation_guidance
            row.reviewer_requirements = ctrl.reviewer_requirements
            row.manual_review_required = ctrl.manual_review_required
            row.version = ctrl.version
            row.review_date = ctrl.review_date
    db.commit()
