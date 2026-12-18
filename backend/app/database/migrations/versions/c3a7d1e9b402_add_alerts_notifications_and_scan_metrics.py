"""add alerts, notifications, and scan check metrics

Revision ID: c3a7d1e9b402
Revises: 9f41a2d8e301
Create Date: 2026-12-18 21:30:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c3a7d1e9b402"
down_revision: Union[str, Sequence[str], None] = "9f41a2d8e301"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _cols(table: str) -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    existing_tables = _tables()
    if "scans" in existing_tables:
        scan_cols = _cols("scans")
        additions = [
            ("scan_type", sa.Column("scan_type", sa.String(length=24), nullable=False, server_default="INITIAL")),
            ("total_checks", sa.Column("total_checks", sa.Integer(), nullable=False, server_default="0")),
            ("passed_checks", sa.Column("passed_checks", sa.Integer(), nullable=False, server_default="0")),
            ("failed_checks", sa.Column("failed_checks", sa.Integer(), nullable=False, server_default="0")),
            ("warning_checks", sa.Column("warning_checks", sa.Integer(), nullable=False, server_default="0")),
            ("manual_checks", sa.Column("manual_checks", sa.Integer(), nullable=False, server_default="0")),
            ("not_tested_checks", sa.Column("not_tested_checks", sa.Integer(), nullable=False, server_default="0")),
            ("not_applicable_checks", sa.Column("not_applicable_checks", sa.Integer(), nullable=False, server_default="0")),
            ("critical_findings", sa.Column("critical_findings", sa.Integer(), nullable=False, server_default="0")),
            ("high_findings", sa.Column("high_findings", sa.Integer(), nullable=False, server_default="0")),
            ("medium_findings", sa.Column("medium_findings", sa.Integer(), nullable=False, server_default="0")),
            ("low_findings", sa.Column("low_findings", sa.Integer(), nullable=False, server_default="0")),
        ]
        for col_name, col_obj in additions:
            if col_name not in scan_cols:
                op.add_column("scans", col_obj)

    if "security_alerts" not in existing_tables:
        op.create_table(
            "security_alerts",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=64), nullable=True),
            sa.Column("scan_id", sa.String(length=64), nullable=True),
            sa.Column("finding_id", sa.String(length=64), nullable=True),
            sa.Column("control_id", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("framework", sa.String(length=16), nullable=False, server_default="SECURITY"),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("severity", sa.String(length=24), nullable=False),
            sa.Column("category", sa.String(length=64), nullable=False, server_default="Security Finding"),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="OPEN"),
            sa.Column("fingerprint", sa.String(length=160), nullable=False),
            sa.Column("related_resource", sa.String(length=1024), nullable=False, server_default=""),
            sa.Column("is_read", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("history_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["finding_id"], ["findings.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_alerts_status_severity", "security_alerts", ["status", "severity"])
        op.create_index("ix_alerts_fingerprint", "security_alerts", ["fingerprint"])
        op.create_index("ix_alerts_project_created", "security_alerts", ["project_id", "created_at"])

    if "notifications" not in existing_tables:
        op.create_table(
            "notifications",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("user_id", sa.String(length=64), nullable=True),
            sa.Column("project_id", sa.String(length=64), nullable=True),
            sa.Column("scan_id", sa.String(length=64), nullable=True),
            sa.Column("alert_id", sa.String(length=64), nullable=True),
            sa.Column("notification_type", sa.String(length=48), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("severity", sa.String(length=24), nullable=False, server_default="Info"),
            sa.Column("is_read", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("related_url", sa.String(length=512), nullable=False, server_default=""),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["alert_id"], ["security_alerts.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_notifications_read_created", "notifications", ["is_read", "created_at"])
        op.create_index("ix_notifications_type", "notifications", ["notification_type"])


def downgrade() -> None:
    existing = _tables()
    if "notifications" in existing:
        op.drop_table("notifications")
    if "security_alerts" in existing:
        op.drop_table("security_alerts")
