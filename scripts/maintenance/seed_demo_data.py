"""Populate safe, clearly labeled [DEMO] synthetic workspace records for evaluation.

Usage (from repository root or backend directory):
    python scripts/maintenance/seed_demo_data.py

All seeded URLs use reserved RFC 2606 documentation domains (*.example.org) and contain
zero real PHI, personal data, or production credentials.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if BACKEND_DIR.is_dir() and str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.compliance.control_registry import sync_controls_to_db  # noqa: E402
from app.compliance.engine import ALL_CONTROLS  # noqa: E402
from app.database.database import SessionLocal, init_db  # noqa: E402
from app.database.models import (  # noqa: E402
    ApplicabilityAssessment,
    AssessmentResult,
    DsarTestRecord,
    Finding,
    ManualEvidence,
    Project,
    ProjectScope,
    Scan,
)


def seed_demo_workspace() -> None:
    init_db()
    db = SessionLocal()
    try:
        sync_controls_to_db(db, ALL_CONTROLS)
        existing = db.query(Project).filter(Project.name.like("[DEMO]%")).first()
        if existing:
            print("Demo records already exist; skipping duplicate seed.")
            return

        proj = Project(
            name="[DEMO] Sample Clinic Portal",
            description="Synthetic demonstration project against reserved RFC 2606 domain.",
            target_url="https://portal.example.org",
            domain="portal.example.org",
        )
        db.add(proj)
        db.flush()

        db.add(
            ProjectScope(
                project_id=proj.id,
                authorization_confirmed=True,
                authorized_domains="portal.example.org",
                approved_third_party_domains="cdn.example.org",
                allowed_paths="/",
                excluded_paths="/logout,/admin",
                max_pages=25,
                max_depth=2,
                request_timeout_ms=5000,
            )
        )

        app_rec = ApplicabilityAssessment(
            project_id=proj.id,
            organization_name="[DEMO] Sample Health Organization",
            hipaa_covered_entity=True,
            hipaa_business_associate=False,
            hipaa_handles_ephi=True,
            hipaa_healthcare_activities=True,
            hipaa_phi_on_behalf=False,
            gdpr_eu_establishment=False,
            gdpr_targets_eu_individuals=True,
            gdpr_monitors_eu_behavior=False,
            gdpr_processes_personal_data=True,
            gdpr_special_category_data=True,
            gdpr_role="Controller",
            gdpr_international_transfers=True,
            hipaa_applicable="LIKELY_APPLICABLE",
            gdpr_applicable="LIKELY_APPLICABLE",
            recommended_framework_mode="both",
            hipaa_rationale="[DEMO] Covered entity handling ePHI requires HIPAA Privacy, Security, and Breach rules.",
            gdpr_rationale="[DEMO] Offering services to EU residents processing special-category health data implicates GDPR Art. 3 & 9.",
            requires_legal_review=True,
        )
        db.add(app_rec)
        db.flush()

        now = datetime.now(timezone.utc)
        scan = Scan(
            project_id=proj.id,
            applicability_id=app_rec.id,
            target_url="https://portal.example.org",
            domain="portal.example.org",
            frameworks="BOTH",
            status="COMPLETED",
            current_stage="Assessment Complete [DEMO]",
            progress_percent=100,
            started_at=now,
            completed_at=now,
            duration_seconds=12,
            pages_crawled=5,
            hipaa_status="WARNING",
            gdpr_status="FAIL",
            findings_count=2,
            steps_json=json.dumps([{"id": "step-1", "label": "Demo Fixture", "description": "Synthetic demonstration scan", "status": "completed"}]),
            logs_json=json.dumps([{"id": "log-1", "timestamp": now.strftime("%Y-%m-%d %H:%M"), "level": "INFO", "stage": "Demo", "message": "[DEMO] Synthetic scan record created for evaluation."}]),
        )
        db.add(scan)
        db.flush()

        db.add(
            AssessmentResult(
                scan_id=scan.id,
                control_id="HIPAA-CHK-001",
                framework="HIPAA",
                status="PASS",
                confidence="High",
                affected_url="https://portal.example.org",
                methodology="Synthetic Demo Fixture",
                expected_result="HTTPS enforced with HSTS.",
                actual_result="Demo pass indicator.",
                evidence_summary="[DEMO] Simulated HTTPS + HSTS observation.",
                remediation="Maintain HSTS preload configuration.",
                manual_verification_required=False,
            )
        )
        db.add(
            AssessmentResult(
                scan_id=scan.id,
                control_id="GDPR-CHK-002",
                framework="GDPR",
                status="FAIL",
                confidence="High",
                affected_url="https://portal.example.org",
                methodology="Synthetic Demo Fixture",
                expected_result="Equal Reject All option on cookie consent banner.",
                actual_result="Simulated missing Reject All button.",
                evidence_summary="[DEMO] Simulated pre-consent analytics banner missing equal Reject All option.",
                remediation="Add first-layer Reject All action matching Accept All prominence.",
                manual_verification_required=True,
            )
        )

        db.add(
            Finding(
                scan_id=scan.id,
                framework="GDPR",
                control_id="GDPR-CHK-002",
                control_reference="GDPR Art. 7 & ePrivacy Art. 5(3)",
                title="[DEMO] Consent Banner Missing First-Layer Reject All Action",
                description="Synthetic demonstration finding illustrating cookie consent asymmetry.",
                affected_url="https://portal.example.org",
                severity="High",
                confidence="High",
                assessment_status="FAIL",
                lifecycle_status="Open",
                manual_review_required=True,
                evidence_summary="[DEMO] Reject All button not present in primary banner.",
                remediation="Provide symmetrical Reject All and Accept All controls.",
            )
        )
        db.add(
            Finding(
                scan_id=scan.id,
                framework="HIPAA",
                control_id="HIPAA-CHK-002",
                control_reference="45 CFR §164.312(e)(1)",
                title="[DEMO] Missing Content-Security-Policy Header",
                description="Synthetic demonstration finding illustrating missing CSP.",
                affected_url="https://portal.example.org",
                severity="Medium",
                confidence="High",
                assessment_status="WARNING",
                lifecycle_status="Open",
                manual_review_required=False,
                evidence_summary="[DEMO] Response headers omitted Content-Security-Policy.",
                remediation="Configure restrictive Content-Security-Policy headers.",
            )
        )

        db.add(
            ManualEvidence(
                project_id=proj.id,
                scan_id=scan.id,
                control_id="HIPAA-CHK-015",
                category="Risk Assessment",
                description="[DEMO] Sample Security Risk Analysis worksheet placeholder.",
                reviewer_name="Compliance Auditor",
                review_status="MANUAL_REVIEW",
                approval_status="PENDING",
                notes="Upload finalized organization risk analysis PDF before approval.",
            )
        )
        db.add(
            DsarTestRecord(
                project_id=proj.id,
                scan_id=scan.id,
                right_type="Export",
                target_endpoint="https://portal.example.org/privacy/export",
                execution_mode="MANUAL_TRACKED",
                status="PENDING",
                due_within_days=30,
                legal_exception_notes="[DEMO] Exclude legally retained billing audit logs if applicable.",
                response_summary="Awaiting synthetic DSAR export verification.",
            )
        )

        db.commit()
        print("Seeded [DEMO] workspace records cleanly.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_workspace()
