"""Branding, private AI profile, consent persistence and Drive deletion ledger.

Revision ID: 0002_governance
Revises: 0001_initial
Create Date: 2026-06-16
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_governance"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("personal_ai_profile", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))
    op.add_column("google_connections", sa.Column("changes_page_token", sa.Text(), nullable=True))
    op.add_column("google_connections", sa.Column("tracking_started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("google_connections", sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True))

    op.create_table(
        "drive_item_ledger",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("google_connection_id", sa.Integer(), sa.ForeignKey("google_connections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_id", sa.String(200), nullable=False),
        sa.Column("name", sa.Text(), nullable=True),
        sa.Column("mime_type", sa.String(255), nullable=True),
        sa.Column("owner_snapshot", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("created_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("modified_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_known_path", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("status", sa.String(40), nullable=False, server_default="active"),
        sa.Column("source", sa.String(40), nullable=False, server_default="metadata"),
        sa.Column("restore_possible", sa.Boolean(), nullable=True),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("removed_detected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
    )
    op.create_index("ix_drive_ledger_org_status", "drive_item_ledger", ["organization_id", "status"])
    op.create_index(
        "ix_drive_ledger_connection_file",
        "drive_item_ledger",
        ["google_connection_id", "file_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_drive_ledger_connection_file", table_name="drive_item_ledger")
    op.drop_index("ix_drive_ledger_org_status", table_name="drive_item_ledger")
    op.drop_table("drive_item_ledger")
    op.drop_column("google_connections", "last_synced_at")
    op.drop_column("google_connections", "tracking_started_at")
    op.drop_column("google_connections", "changes_page_token")
    op.drop_column("users", "personal_ai_profile")
