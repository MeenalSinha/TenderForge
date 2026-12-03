"""Phase 4 advanced document intelligence: versioning, job progress/retries, and block metadata.

Revision ID: 007_phase4_document_intelligence
Revises: 006_phase3_identity_security
Create Date: 2026-12-03
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "007_phase4_document_intelligence"
down_revision: Union[str, None] = "006_phase3_identity_security"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("current_version", sa.Integer(), nullable=False, server_default="1")
        )

    with op.batch_alter_table("processing_jobs", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0")
        )
        batch_op.add_column(
            sa.Column("max_retries", sa.Integer(), nullable=False, server_default="3")
        )
        batch_op.add_column(sa.Column("idempotency_key", sa.String(length=128), nullable=True))
        batch_op.add_column(sa.Column("cancelled_at", sa.DateTime(), nullable=True))
        batch_op.create_index("ix_processing_jobs_idempotency_key", ["idempotency_key"], unique=False)

    with op.batch_alter_table("extracted_contents", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("block_type", sa.String(length=32), nullable=False, server_default="text")
        )
        batch_op.add_column(sa.Column("metadata_json", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("extracted_contents", schema=None) as batch_op:
        batch_op.drop_column("metadata_json")
        batch_op.drop_column("block_type")

    with op.batch_alter_table("processing_jobs", schema=None) as batch_op:
        batch_op.drop_index("ix_processing_jobs_idempotency_key")
        batch_op.drop_column("cancelled_at")
        batch_op.drop_column("idempotency_key")
        batch_op.drop_column("max_retries")
        batch_op.drop_column("progress_percent")

    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.drop_column("current_version")
