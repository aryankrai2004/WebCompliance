"""comprehensive_platform

Revision ID: 82912b56f4ae
Revises: 2aa8c36f3dae
Create Date: 2026-12-18 20:09:10.095359
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "82912b56f4ae"
down_revision = "2aa8c36f3dae"
branch_labels = None
depends_on = None


def _existing_tables() -> set[str]:
    bind = op.get_bind()
    return set(sa.inspect(bind).get_table_names())


def _existing_columns(table: str) -> set[str]:
    bind = op.get_bind()
    return {col["name"] for col in sa.inspect(bind).get_columns(table)}


def _add_column_if_missing(table: str, column: sa.Column) -> None:
    if column.name not in _existing_columns(table):
        op.add_column(table, column)


def upgrade() -> None:
    tables = _existing_tables()

    if "applicability_assessments" not in tables:
        op.create_table(
            "applicability_assessments",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=True),
            sa.Column("organization_name", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("hipaa_covered_entity", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("hipaa_business_associate", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("hipaa_handles_ephi", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("hipaa_healthcare_activities", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("hipaa_phi_on_behalf", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("gdpr_eu_establishment", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("gdpr_targets_eu_individuals", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("gdpr_monitors_eu_behavior", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("gdpr_processes_personal_data", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("gdpr_special_category_data", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("gdpr_role", sa.String(length=32), nullable=False, server_default="Controller"),
            sa.Column("gdpr_international_transfers", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("hipaa_applicable", sa.String(length=32), nullable=False, server_default="UNDETERMINED"),
            sa.Column("gdpr_applicable", sa.String(length=32), nullable=False, server_default="UNDETERMINED"),
            sa.Column("recommended_framework_mode", sa.String(length=16), nullable=False, server_default="both"),
            sa.Column("hipaa_rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("gdpr_rationale", sa.Text(), nullable=False, server_default=""),
            sa.Column("requires_legal_review", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_applicability_assessments_project_id", "applicability_assessments", ["project_id"])

    if "consent_test_results" not in tables:
        op.create_table(
            "consent_test_results",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("scan_id", sa.String(length=64), nullable=False),
            sa.Column("executed", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("banner_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("reject_button_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("accept_button_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("withdrawal_control_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("initial_cookies_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("initial_storage_keys_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("pre_consent_third_party_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("post_reject_cookies_count", sa.Integer(), nullable=True),
            sa.Column("post_reject_third_party_count", sa.Integer(), nullable=True),
            sa.Column("post_accept_cookies_count", sa.Integer(), nullable=True),
            sa.Column("post_accept_third_party_count", sa.Integer(), nullable=True),
            sa.Column("post_withdraw_cookies_count", sa.Integer(), nullable=True),
            sa.Column("persisted_after_reload", sa.Boolean(), nullable=True),
            sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("scan_id"),
        )

    if "dsar_test_records" not in tables:
        op.create_table(
            "dsar_test_records",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=True),
            sa.Column("scan_id", sa.String(length=64), nullable=True),
            sa.Column("right_type", sa.String(length=48), nullable=False),
            sa.Column("target_endpoint", sa.String(length=1024), nullable=False, server_default=""),
            sa.Column("execution_mode", sa.String(length=32), nullable=False, server_default="MANUAL_TRACKED"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
            sa.Column("due_within_days", sa.Integer(), nullable=False, server_default="30"),
            sa.Column("legal_exception_notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("response_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )

    if "finding_history" not in tables:
        op.create_table(
            "finding_history",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("finding_id", sa.String(length=64), nullable=False),
            sa.Column("actor", sa.String(length=120), nullable=False, server_default="system"),
            sa.Column("event_type", sa.String(length=64), nullable=False),
            sa.Column("previous_value", sa.String(length=120), nullable=False, server_default=""),
            sa.Column("new_value", sa.String(length=120), nullable=False, server_default=""),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["finding_id"], ["findings.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_finding_history_finding_id", "finding_history", ["finding_id"])

    _add_column_if_missing("assessment_results", sa.Column("methodology", sa.String(length=120), nullable=False, server_default=""))
    _add_column_if_missing("assessment_results", sa.Column("expected_result", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("assessment_results", sa.Column("actual_result", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("assessment_results", sa.Column("retest_status", sa.String(length=32), nullable=False, server_default="INITIAL"))
    _add_column_if_missing("assessment_results", sa.Column("approval_status", sa.String(length=32), nullable=False, server_default="PENDING"))
    _add_column_if_missing("assessment_results", sa.Column("reviewed_by", sa.String(length=120), nullable=True))
    _add_column_if_missing("assessment_results", sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))

    _add_column_if_missing("compliance_controls", sa.Column("specification_type", sa.String(length=32), nullable=False, server_default="Required"))
    _add_column_if_missing("compliance_controls", sa.Column("applicability_conditions", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("compliance_controls", sa.Column("automation_level", sa.String(length=32), nullable=False, server_default="AUTOMATED"))
    _add_column_if_missing("compliance_controls", sa.Column("expected_result", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("compliance_controls", sa.Column("reviewer_requirements", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("compliance_controls", sa.Column("version", sa.String(length=24), nullable=False, server_default="2.0.0"))
    _add_column_if_missing("compliance_controls", sa.Column("review_date", sa.String(length=32), nullable=False, server_default="2026-12-18"))

    _add_column_if_missing("findings", sa.Column("retest_status", sa.String(length=32), nullable=False, server_default="INITIAL"))
    _add_column_if_missing("findings", sa.Column("previous_finding_id", sa.String(length=64), nullable=True))

    _add_column_if_missing("gdpr_tracker_observations", sa.Column("storage_type", sa.String(length=32), nullable=False, server_default="Network/Cookie"))
    _add_column_if_missing("gdpr_tracker_observations", sa.Column("post_reject_blocked", sa.Boolean(), nullable=True))
    _add_column_if_missing("gdpr_tracker_observations", sa.Column("jurisdiction_status", sa.String(length=32), nullable=False, server_default="UNVERIFIED"))

    _add_column_if_missing("manual_evidence", sa.Column("project_id", sa.String(length=64), nullable=True))
    _add_column_if_missing("manual_evidence", sa.Column("category", sa.String(length=64), nullable=False, server_default="HIPAA Policy"))
    _add_column_if_missing("manual_evidence", sa.Column("description", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("manual_evidence", sa.Column("approval_status", sa.String(length=32), nullable=False, server_default="PENDING"))
    _add_column_if_missing("manual_evidence", sa.Column("approved_by", sa.String(length=120), nullable=True))
    _add_column_if_missing("manual_evidence", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))
    _add_column_if_missing("manual_evidence", sa.Column("reviewer_notes", sa.Text(), nullable=False, server_default=""))
    _add_column_if_missing("manual_evidence", sa.Column("expiration_date", sa.String(length=32), nullable=True))
    _add_column_if_missing("manual_evidence", sa.Column("attachment_name", sa.String(length=255), nullable=True))
    _add_column_if_missing("manual_evidence", sa.Column("attachment_size", sa.Integer(), nullable=True))
    _add_column_if_missing("manual_evidence", sa.Column("attachment_mime", sa.String(length=120), nullable=True))

    _add_column_if_missing("scan_jobs", sa.Column("pause_requested", sa.Boolean(), nullable=False, server_default=sa.false()))

    _add_column_if_missing("scans", sa.Column("parent_scan_id", sa.String(length=64), nullable=True))
    _add_column_if_missing("scans", sa.Column("applicability_id", sa.String(length=64), nullable=True))
    _add_column_if_missing("scans", sa.Column("consent_test_summary_json", sa.Text(), nullable=False, server_default="{}"))
    _add_column_if_missing("scans", sa.Column("security_summary_json", sa.Text(), nullable=False, server_default="{}"))
    _add_column_if_missing("scans", sa.Column("synthetic_auth_summary_json", sa.Text(), nullable=False, server_default="{}"))

    bind = op.get_bind()
    existing_idx = {idx["name"] for idx in sa.inspect(bind).get_indexes("scans")}
    if "ix_scans_parent_scan_id" not in existing_idx:
        op.create_index("ix_scans_parent_scan_id", "scans", ["parent_scan_id"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    existing_idx = {idx["name"] for idx in sa.inspect(bind).get_indexes("scans")}
    if "ix_scans_parent_scan_id" in existing_idx:
        op.drop_index("ix_scans_parent_scan_id", table_name="scans")

    for col in (
        "synthetic_auth_summary_json",
        "security_summary_json",
        "consent_test_summary_json",
        "applicability_id",
        "parent_scan_id",
    ):
        if col in _existing_columns("scans"):
            op.drop_column("scans", col)

    if "pause_requested" in _existing_columns("scan_jobs"):
        op.drop_column("scan_jobs", "pause_requested")

    for col in (
        "attachment_mime",
        "attachment_size",
        "attachment_name",
        "expiration_date",
        "reviewer_notes",
        "approved_at",
        "approved_by",
        "approval_status",
        "description",
        "category",
        "project_id",
    ):
        if col in _existing_columns("manual_evidence"):
            op.drop_column("manual_evidence", col)

    for table in (
        "finding_history",
        "dsar_test_records",
        "consent_test_results",
        "applicability_assessments",
    ):
        if table in _existing_tables():
            op.drop_table(table)
