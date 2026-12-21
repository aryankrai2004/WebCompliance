from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid(prefix: str = "") -> str:
    uid = uuid.uuid4().hex[:12].upper()
    return f"{prefix}{uid}" if prefix else str(uuid.uuid4())


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("USR-"))
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="auditor", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_token_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    verification_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    terms_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    terms_accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    search_history_retention_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    sessions: Mapped[list["UserSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    search_history_entries: Mapped[list["SearchHistory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("PRJ-"))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    target_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    owner_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    scope: Mapped[Optional["ProjectScope"]] = relationship(
        back_populates="project", uselist=False, cascade="all, delete-orphan"
    )
    scans: Mapped[list["Scan"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ProjectScope(Base, TimestampMixin):
    __tablename__ = "project_scopes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("SCP-"))
    project_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    authorization_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    authorized_domains: Mapped[str] = mapped_column(Text, default="", nullable=False)
    approved_third_party_domains: Mapped[str] = mapped_column(Text, default="", nullable=False)
    allowed_paths: Mapped[str] = mapped_column(Text, default="", nullable=False)
    excluded_paths: Mapped[str] = mapped_column(Text, default="", nullable=False)
    max_pages: Mapped[int] = mapped_column(Integer, default=150, nullable=False)
    max_depth: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    request_timeout_ms: Mapped[int] = mapped_column(Integer, default=8000, nullable=False)

    project: Mapped["Project"] = relationship(back_populates="scope")


class ApplicabilityAssessment(Base, TimestampMixin):
    __tablename__ = "applicability_assessments"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("APL-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    organization_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    # HIPAA applicability inputs
    hipaa_covered_entity: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hipaa_business_associate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hipaa_handles_ephi: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hipaa_healthcare_activities: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    hipaa_phi_on_behalf: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # GDPR applicability inputs
    gdpr_eu_establishment: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gdpr_targets_eu_individuals: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gdpr_monitors_eu_behavior: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gdpr_processes_personal_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    gdpr_special_category_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    gdpr_role: Mapped[str] = mapped_column(String(32), default="Controller", nullable=False)
    gdpr_international_transfers: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Outputs
    hipaa_applicable: Mapped[str] = mapped_column(String(32), default="UNDETERMINED", nullable=False)  # APPLICABLE|NOT_APPLICABLE|NEEDS_REVIEW
    gdpr_applicable: Mapped[str] = mapped_column(String(32), default="UNDETERMINED", nullable=False)
    recommended_framework_mode: Mapped[str] = mapped_column(String(16), default="both", nullable=False)
    hipaa_rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)
    gdpr_rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)
    requires_legal_review: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Scan(Base, TimestampMixin):
    __tablename__ = "scans"
    __table_args__ = (
        Index("ix_scans_user_created", "user_id", "created_at"),
        Index("ix_scans_domain_created", "domain", "created_at"),
        Index("ix_scans_project_created", "project_id", "created_at"),
        Index("ix_scans_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("SCN-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    parent_scan_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    applicability_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    scan_type: Mapped[str] = mapped_column(String(24), default="INITIAL", nullable=False)  # INITIAL|RETEST|SCHEDULED
    target_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    frameworks: Mapped[str] = mapped_column(String(16), default="BOTH", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    current_stage: Mapped[str] = mapped_column(String(120), default="Queued", nullable=False)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hipaa_status: Mapped[str] = mapped_column(String(32), default="NOT_APPLICABLE", nullable=False)
    gdpr_status: Mapped[str] = mapped_column(String(32), default="NOT_APPLICABLE", nullable=False)
    pages_crawled: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_pages_planned: Mapped[int] = mapped_column(Integer, default=150, nullable=False)
    findings_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_checks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    passed_checks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed_checks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    warning_checks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    manual_checks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    not_tested_checks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    not_applicable_checks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    critical_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    high_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    medium_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    low_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    steps_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    logs_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    consent_test_summary_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    security_summary_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    synthetic_auth_summary_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)

    project: Mapped[Optional["Project"]] = relationship(back_populates="scans")
    configuration: Mapped[Optional["ScanConfiguration"]] = relationship(
        back_populates="scan", uselist=False, cascade="all, delete-orphan"
    )
    job: Mapped[Optional["ScanJob"]] = relationship(
        back_populates="scan", uselist=False, cascade="all, delete-orphan"
    )
    assessment_results: Mapped[list["AssessmentResult"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )
    findings: Mapped[list["Finding"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )


class ScanConfiguration(Base, TimestampMixin):
    __tablename__ = "scan_configurations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("CFG-"))
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    authorization_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    authorized_target_domains: Mapped[str] = mapped_column(Text, default="", nullable=False)
    approved_third_party_domains: Mapped[str] = mapped_column(Text, default="", nullable=False)
    max_pages: Mapped[int] = mapped_column(Integer, default=150, nullable=False)
    max_depth: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    request_timeout_ms: Mapped[int] = mapped_column(Integer, default=8000, nullable=False)
    framework_mode: Mapped[str] = mapped_column(String(16), default="both", nullable=False)
    modules_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    privacy_safeguards_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    openapi_spec_raw: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    scan: Mapped["Scan"] = relationship(back_populates="configuration")


class ScanJob(Base, TimestampMixin):
    __tablename__ = "scan_jobs"
    __table_args__ = (Index("ix_scan_jobs_status", "status"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("JOB-"))
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    pause_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    worker_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    scan: Mapped["Scan"] = relationship(back_populates="job")


class ComplianceControl(Base, TimestampMixin):
    __tablename__ = "compliance_controls"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    framework: Mapped[str] = mapped_column(String(16), nullable=False, index=True)  # HIPAA|GDPR
    category: Mapped[str] = mapped_column(String(160), nullable=False)
    safeguard_type: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    reference: Mapped[str] = mapped_column(String(120), nullable=False)
    specification_type: Mapped[str] = mapped_column(String(32), default="Required", nullable=False)  # Required|Addressable|N/A
    applicability_conditions: Mapped[str] = mapped_column(Text, default="", nullable=False)
    default_severity: Mapped[str] = mapped_column(String(24), default="Medium", nullable=False)
    assessment_method: Mapped[str] = mapped_column(String(32), default="AUTOMATED", nullable=False)
    automation_level: Mapped[str] = mapped_column(String(32), default="AUTOMATED", nullable=False)
    expected_result: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_requirements: Mapped[str] = mapped_column(Text, default="", nullable=False)
    remediation_guidance: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reviewer_requirements: Mapped[str] = mapped_column(Text, default="", nullable=False)
    manual_review_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    version: Mapped[str] = mapped_column(String(24), default="2.0.0", nullable=False)
    review_date: Mapped[str] = mapped_column(String(32), default="2026-12-18", nullable=False)


class AssessmentResult(Base, TimestampMixin):
    __tablename__ = "assessment_results"
    __table_args__ = (
        UniqueConstraint("scan_id", "control_id", name="uq_assessment_scan_control"),
        Index("ix_assessment_scan_fw", "scan_id", "framework"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("RES-"))
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False
    )
    control_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("compliance_controls.id", ondelete="CASCADE"), nullable=False
    )
    framework: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # PASS|FAIL|WARNING|NEEDS_REVIEW|MANUAL_REVIEW|NOT_TESTED|NOT_APPLICABLE|ERROR
    confidence: Mapped[str] = mapped_column(String(16), default="Medium", nullable=False)
    manual_verification_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    affected_url: Mapped[str] = mapped_column(String(1024), default="", nullable=False)
    methodology: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    expected_result: Mapped[str] = mapped_column(Text, default="", nullable=False)
    actual_result: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    remediation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    retest_status: Mapped[str] = mapped_column(String(32), default="INITIAL", nullable=False)
    approval_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    scan: Mapped["Scan"] = relationship(back_populates="assessment_results")
    control: Mapped["ComplianceControl"] = relationship()


class Finding(Base, TimestampMixin):
    __tablename__ = "findings"
    __table_args__ = (
        Index("ix_findings_user_fw", "user_id", "framework"),
        Index("ix_findings_scan_fw", "scan_id", "framework"),
        Index("ix_findings_severity", "severity"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("FND-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False
    )
    control_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("compliance_controls.id", ondelete="CASCADE"), nullable=False
    )
    framework: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    affected_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    control_reference: Mapped[str] = mapped_column(String(120), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    confidence: Mapped[str] = mapped_column(String(16), default="Medium", nullable=False)
    assessment_status: Mapped[str] = mapped_column(String(32), nullable=False)
    lifecycle_status: Mapped[str] = mapped_column(String(32), default="Open", nullable=False)
    retest_status: Mapped[str] = mapped_column(String(32), default="INITIAL", nullable=False)
    previous_finding_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    manual_review_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    technical_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    impact: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    remediation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    scan: Mapped["Scan"] = relationship(back_populates="findings")
    evidences: Mapped[list["Evidence"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    comments: Mapped[list["ReviewerComment"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    history_events: Mapped[list["FindingHistory"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )


class FindingHistory(Base):
    __tablename__ = "finding_history"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("FHS-"))
    finding_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor: Mapped[str] = mapped_column(String(120), default="system", nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_value: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    new_value: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    finding: Mapped["Finding"] = relationship(back_populates="history_events")


class Evidence(Base, TimestampMixin):
    __tablename__ = "evidence"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("EVD-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    finding_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("findings.id", ondelete="CASCADE"), nullable=True
    )
    control_id: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(48), nullable=False)
    affected_url: Mapped[str] = mapped_column(String(1024), default="", nullable=False)
    redacted_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    sha256_digest: Mapped[str] = mapped_column(String(64), default="", nullable=False)

    finding: Mapped[Optional["Finding"]] = relationship(back_populates="evidences")


class GdprTrackerObservation(Base, TimestampMixin):
    __tablename__ = "gdpr_tracker_observations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("TRK-"))
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vendor_name: Mapped[str] = mapped_column(String(200), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    storage_type: Mapped[str] = mapped_column(String(32), default="Network/Cookie", nullable=False)
    loaded_pre_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    post_reject_blocked: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    cookies_set_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    transfer_region: Mapped[str] = mapped_column(String(120), default="Unverified Jurisdiction", nullable=False)
    jurisdiction_status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED", nullable=False)
    transfer_disclosure_found: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="WARNING", nullable=False)


class ConsentTestResult(Base, TimestampMixin):
    __tablename__ = "consent_test_results"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("CNS-"))
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    executed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    banner_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reject_button_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    accept_button_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    withdrawal_control_detected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    initial_cookies_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    initial_storage_keys_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pre_consent_third_party_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    post_reject_cookies_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    post_reject_third_party_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    post_accept_cookies_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    post_accept_third_party_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    post_withdraw_cookies_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    persisted_after_reload: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)


class DsarTestRecord(Base, TimestampMixin):
    __tablename__ = "dsar_test_records"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("DSR-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    scan_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="SET NULL"), nullable=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    right_type: Mapped[str] = mapped_column(String(48), nullable=False)  # Access|Export|Rectification|Erasure|Restriction|Objection|WithdrawConsent
    target_endpoint: Mapped[str] = mapped_column(String(1024), default="", nullable=False)
    execution_mode: Mapped[str] = mapped_column(String(32), default="MANUAL_TRACKED", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)  # PENDING|PASSED|FAILED|LEGAL_EXCEPTION|NEEDS_REVIEW
    due_within_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    legal_exception_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    response_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)


class Report(Base, TimestampMixin):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("RPT-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    scan_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    target_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    framework: Mapped[str] = mapped_column(String(16), nullable=False)
    generated_by: Mapped[str] = mapped_column(String(120), default="Auditor", nullable=False)
    total_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    critical_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    high_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    pdf_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    excel_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    json_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    csv_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)


class ManualEvidence(Base, TimestampMixin):
    __tablename__ = "manual_evidence"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("MEV-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    scan_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="SET NULL"), nullable=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    control_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("compliance_controls.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(64), default="HIPAA Policy", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reviewer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), default="MANUAL_REVIEW", nullable=False)
    approval_status: Mapped[str] = mapped_column(String(32), default="PENDING", nullable=False)
    approved_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewer_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    expiration_date: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    attachment_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    attachment_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    attachment_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    attachment_mime: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)


class ReviewerComment(Base, TimestampMixin):
    __tablename__ = "reviewer_comments"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("CMT-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    finding_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_name: Mapped[str] = mapped_column(String(120), nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)

    finding: Mapped["Finding"] = relationship(back_populates="comments")


class ScanSchedule(Base, TimestampMixin):
    __tablename__ = "scan_schedules"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("SCH-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    cron_expression: Mapped[str] = mapped_column(String(64), nullable=False)
    framework_mode: Mapped[str] = mapped_column(String(16), default="both", nullable=False)
    authorization_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("AUD-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(120), default="system", nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    result: Mapped[str] = mapped_column(String(32), default="SUCCESS", nullable=False)
    detail: Mapped[str] = mapped_column(Text, default="", nullable=False)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)


class UserSession(Base):
    __tablename__ = "user_sessions"
    __table_args__ = (
        Index("ix_user_sessions_user_active", "user_id", "is_active"),
        Index("ix_user_sessions_expires", "expires_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("SES-"))
    user_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_identifier_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    access_jti: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    device_name: Mapped[str] = mapped_column(String(200), default="Web Browser", nullable=False)
    ip_address: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    user_agent: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship(back_populates="sessions")


class SearchHistory(Base):
    __tablename__ = "search_history"
    __table_args__ = (
        Index("ix_search_history_user_created", "user_id", "created_at"),
        Index("ix_search_history_user_category", "user_id", "category"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("SRH-"))
    user_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    query: Mapped[str] = mapped_column(String(512), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="general", nullable=False)
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    scan_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user: Mapped["User"] = relationship(back_populates="search_history_entries")


class ApplicationSetting(Base, TimestampMixin):
    __tablename__ = "application_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value_json: Mapped[str] = mapped_column(Text, nullable=False)


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class SecurityAlert(Base, TimestampMixin):
    __tablename__ = "security_alerts"
    __table_args__ = (
        Index("ix_alerts_user_status", "user_id", "status"),
        Index("ix_alerts_status_severity", "status", "severity"),
        Index("ix_alerts_fingerprint", "fingerprint"),
        Index("ix_alerts_project_created", "project_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("ALT-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    scan_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=True, index=True
    )
    finding_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("findings.id", ondelete="SET NULL"), nullable=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    control_id: Mapped[str] = mapped_column(String(64), default="", nullable=False)
    framework: Mapped[str] = mapped_column(String(16), default="SECURITY", nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)  # Critical|High|Medium|Low
    category: Mapped[str] = mapped_column(String(64), default="Security Finding", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="OPEN", nullable=False)  # OPEN|ACKNOWLEDGED|IN_PROGRESS|RESOLVED|DISMISSED
    assigned_to: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    fingerprint: Mapped[str] = mapped_column(String(160), nullable=False)
    related_resource: Mapped[str] = mapped_column(String(1024), default="", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    dismissed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    history_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_read", "user_id", "is_read", "created_at"),
        Index("ix_notifications_read_created", "is_read", "created_at"),
        Index("ix_notifications_type", "notification_type"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: new_uuid("NTF-"))
    user_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    scan_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("scans.id", ondelete="CASCADE"), nullable=True
    )
    alert_id: Mapped[Optional[str]] = mapped_column(
        String(64), ForeignKey("security_alerts.id", ondelete="CASCADE"), nullable=True
    )
    is_legacy_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    notification_type: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="Info", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    related_url: Mapped[str] = mapped_column(String(512), default="", nullable=False)
