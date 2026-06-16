"""Drive content intelligence index.

Revision ID: 0003_content_intelligence
Revises: 0002_governance
Create Date: 2026-06-16
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_content_intelligence"
down_revision: Union[str, None] = "0002_governance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "drive_content_index",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("google_connection_id", sa.Integer(), sa.ForeignKey("google_connections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_id", sa.String(200), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("mime_type", sa.String(255), nullable=False),
        sa.Column("source_modified_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("structured_content", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("category", sa.String(120), nullable=True),
        sa.Column("subject", sa.String(120), nullable=True),
        sa.Column("topic", sa.String(240), nullable=True),
        sa.Column("subtopic", sa.String(300), nullable=True),
        sa.Column("chapter", sa.String(240), nullable=True),
        sa.Column("grade", sa.String(80), nullable=True),
        sa.Column("language", sa.String(80), nullable=True),
        sa.Column("status", sa.String(40), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("indexed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_content_index_org_status", "drive_content_index", ["organization_id", "status"])
    op.create_index("ix_content_index_connection_file", "drive_content_index", ["google_connection_id", "file_id"], unique=True)
    op.create_index("ix_content_index_subject_topic", "drive_content_index", ["organization_id", "subject", "topic"])


def downgrade() -> None:
    op.drop_index("ix_content_index_subject_topic", table_name="drive_content_index")
    op.drop_index("ix_content_index_connection_file", table_name="drive_content_index")
    op.drop_index("ix_content_index_org_status", table_name="drive_content_index")
    op.drop_table("drive_content_index")
