"""add multi-user ownership, alert lifecycle fields, and safe legacy data flagging

Revision ID: e5f9a3b2d104
Revises: d4e8f2a1c903
Create Date: 2026-12-21 20:30:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e5f9a3b2d104"
down_revision: Union[str, Sequence[str], None] = "d4e8f2a1c903"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _cols(table: str) -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def _indexes(table: str) -> set[str]:
    return {idx["name"] for idx in sa.inspect(op.get_bind()).get_indexes(table)}


def upgrade() -> None:
    existing = _tables()

    tables_adding_user_id = [
        "applicability_assessments",
        "scans",
        "findings",
        "evidence",
        "dsar_test_records",
        "reports",
        "manual_evidence",
        "reviewer_comments",
        "scan_schedules",
        "security_alerts",
    ]
    for tbl in tables_adding_user_id:
        if tbl in existing:
            cols = _cols(tbl)
            if "user_id" not in cols:
                op.add_column(tbl, sa.Column("user_id", sa.String(length=64), nullable=True))
                op.create_index(f"ix_{tbl}_user_id", tbl, ["user_id"])

    if "reports" in existing and "project_id" not in _cols("reports"):
        op.add_column("reports", sa.Column("project_id", sa.String(length=64), nullable=True))
        op.create_index("ix_reports_project_id", "reports", ["project_id"])

    tables_adding_legacy_flag = [
        "projects",
        "applicability_assessments",
        "scans",
        "findings",
        "evidence",
        "dsar_test_records",
        "reports",
        "manual_evidence",
        "scan_schedules",
        "security_alerts",
        "notifications",
    ]
    for tbl in tables_adding_legacy_flag:
        if tbl in existing and "is_legacy_unassigned" not in _cols(tbl):
            op.add_column(
                tbl,
                sa.Column("is_legacy_unassigned", sa.Boolean(), nullable=False, server_default="0"),
            )
            op.create_index(f"ix_{tbl}_is_legacy_unassigned", tbl, ["is_legacy_unassigned"])

    if "security_alerts" in existing:
        alert_cols = _cols("security_alerts")
        if "assigned_to" not in alert_cols:
            op.add_column("security_alerts", sa.Column("assigned_to", sa.String(length=120), nullable=True))
        if "occurrence_count" not in alert_cols:
            op.add_column(
                "security_alerts",
                sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="1"),
            )
        if "dismissed_at" not in alert_cols:
            op.add_column(
                "security_alerts",
                sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
            )
        if "ix_alerts_user_status" not in _indexes("security_alerts"):
            op.create_index("ix_alerts_user_status", "security_alerts", ["user_id", "status"])

    if "scans" in existing and "ix_scans_user_created" not in _indexes("scans"):
        op.create_index("ix_scans_user_created", "scans", ["user_id", "created_at"])
    if "findings" in existing and "ix_findings_user_fw" not in _indexes("findings"):
        op.create_index("ix_findings_user_fw", "findings", ["user_id", "framework"])
    if "notifications" in existing and "ix_notifications_user_read" not in _indexes("notifications"):
        op.create_index("ix_notifications_user_read", "notifications", ["user_id", "is_read", "created_at"])

    # Safe historical backfill ONLY when deterministic parent ownership already exists.
    # Never guess owners or assign legacy unowned records to arbitrary users.
    bind = op.get_bind()
    if {"scans", "projects"}.issubset(existing):
        bind.execute(
            sa.text(
                "UPDATE scans SET user_id = (SELECT owner_id FROM projects WHERE projects.id = scans.project_id) "
                "WHERE user_id IS NULL AND project_id IS NOT NULL"
            )
        )
    if {"findings", "scans"}.issubset(existing):
        bind.execute(
            sa.text(
                "UPDATE findings SET user_id = (SELECT user_id FROM scans WHERE scans.id = findings.scan_id) "
                "WHERE user_id IS NULL AND scan_id IS NOT NULL"
            )
        )
    if {"evidence", "scans"}.issubset(existing):
        bind.execute(
            sa.text(
                "UPDATE evidence SET user_id = (SELECT user_id FROM scans WHERE scans.id = evidence.scan_id) "
                "WHERE user_id IS NULL AND scan_id IS NOT NULL"
            )
        )
    if {"reports", "scans"}.issubset(existing):
        bind.execute(
            sa.text(
                "UPDATE reports SET user_id = (SELECT user_id FROM scans WHERE scans.id = reports.scan_id), "
                "project_id = COALESCE(project_id, (SELECT project_id FROM scans WHERE scans.id = reports.scan_id)) "
                "WHERE scan_id IS NOT NULL"
            )
        )
    if {"security_alerts", "scans"}.issubset(existing):
        bind.execute(
            sa.text(
                "UPDATE security_alerts SET user_id = (SELECT user_id FROM scans WHERE scans.id = security_alerts.scan_id) "
                "WHERE user_id IS NULL AND scan_id IS NOT NULL"
            )
        )
    if {"notifications", "scans"}.issubset(existing):
        bind.execute(
            sa.text(
                "UPDATE notifications SET user_id = (SELECT user_id FROM scans WHERE scans.id = notifications.scan_id) "
                "WHERE user_id IS NULL AND scan_id IS NOT NULL"
            )
        )

    # Mark remaining unowned pre-migration records as legacy_unassigned so normal users never inherit them.
    if "projects" in existing:
        bind.execute(sa.text("UPDATE projects SET is_legacy_unassigned = 1 WHERE owner_id IS NULL"))
    for tbl in (
        "applicability_assessments",
        "scans",
        "findings",
        "evidence",
        "dsar_test_records",
        "reports",
        "manual_evidence",
        "scan_schedules",
        "security_alerts",
        "notifications",
    ):
        if tbl in existing:
            bind.execute(sa.text(f"UPDATE {tbl} SET is_legacy_unassigned = 1 WHERE user_id IS NULL"))


def downgrade() -> None:
    pass
