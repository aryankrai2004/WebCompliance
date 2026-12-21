"""add user verification, sessions, audit metadata, and search history

Revision ID: d4e8f2a1c903
Revises: c3a7d1e9b402
Create Date: 2026-12-21 19:50:00.000000

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d4e8f2a1c903"
down_revision: Union[str, Sequence[str], None] = "c3a7d1e9b402"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _cols(table: str) -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    existing = _tables()

    if "users" in existing:
        user_cols = _cols("users")
        user_additions = [
            ("is_verified", sa.Column("is_verified", sa.Boolean(), nullable=False, server_default="0")),
            ("verification_token_hash", sa.Column("verification_token_hash", sa.String(length=128), nullable=True)),
            ("verification_sent_at", sa.Column("verification_sent_at", sa.DateTime(timezone=True), nullable=True)),
            ("terms_accepted", sa.Column("terms_accepted", sa.Boolean(), nullable=False, server_default="0")),
            ("terms_accepted_at", sa.Column("terms_accepted_at", sa.DateTime(timezone=True), nullable=True)),
            ("last_login_at", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True)),
            ("search_history_retention_days", sa.Column("search_history_retention_days", sa.Integer(), nullable=True)),
        ]
        for col_name, col_obj in user_additions:
            if col_name not in user_cols:
                op.add_column("users", col_obj)

    if "audit_logs" in existing:
        audit_cols = _cols("audit_logs")
        if "user_id" not in audit_cols:
            op.add_column("audit_logs", sa.Column("user_id", sa.String(length=64), nullable=True))
            op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"])
        if "result" not in audit_cols:
            op.add_column(
                "audit_logs",
                sa.Column("result", sa.String(length=32), nullable=False, server_default="SUCCESS"),
            )
        if "metadata_json" not in audit_cols:
            op.add_column(
                "audit_logs",
                sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            )

    if "user_sessions" not in existing:
        op.create_table(
            "user_sessions",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("user_id", sa.String(length=64), nullable=False),
            sa.Column("session_identifier_hash", sa.String(length=128), nullable=False),
            sa.Column("access_jti", sa.String(length=64), nullable=False),
            sa.Column("device_name", sa.String(length=200), nullable=False, server_default="Web Browser"),
            sa.Column("ip_address", sa.String(length=64), nullable=False, server_default=""),
            sa.Column("user_agent", sa.String(length=255), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("session_identifier_hash"),
        )
        op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
        op.create_index("ix_user_sessions_session_identifier_hash", "user_sessions", ["session_identifier_hash"])
        op.create_index("ix_user_sessions_access_jti", "user_sessions", ["access_jti"])
        op.create_index("ix_user_sessions_user_active", "user_sessions", ["user_id", "is_active"])
        op.create_index("ix_user_sessions_expires", "user_sessions", ["expires_at"])

    if "search_history" not in existing:
        op.create_table(
            "search_history",
            sa.Column("id", sa.String(length=64), nullable=False),
            sa.Column("user_id", sa.String(length=64), nullable=False),
            sa.Column("query", sa.String(length=512), nullable=False),
            sa.Column("category", sa.String(length=64), nullable=False, server_default="general"),
            sa.Column("project_id", sa.String(length=64), nullable=True),
            sa.Column("scan_id", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_search_history_user_id", "search_history", ["user_id"])
        op.create_index("ix_search_history_project_id", "search_history", ["project_id"])
        op.create_index("ix_search_history_scan_id", "search_history", ["scan_id"])
        op.create_index("ix_search_history_created_at", "search_history", ["created_at"])
        op.create_index("ix_search_history_user_created", "search_history", ["user_id", "created_at"])
        op.create_index("ix_search_history_user_category", "search_history", ["user_id", "category"])


def downgrade() -> None:
    existing = _tables()
    if "search_history" in existing:
        op.drop_table("search_history")
    if "user_sessions" in existing:
        op.drop_table("user_sessions")
