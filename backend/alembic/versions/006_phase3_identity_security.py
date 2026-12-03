"""Phase 3 identity and security enhancements: invitations, session tracking, member status.

Revision ID: 006_phase3_identity_security
Revises: 005_phase5_procurement_intelligence
Create Date: 2025-01-26 14:00:00.000000

"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "006_phase3_identity_security"
down_revision: Union[str, None] = "005_phase5_procurement_intelligence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add invitation system, session tracking, and member status columns."""
    # 1. Create invitations table
    op.create_table(
        "invitations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=64), nullable=False),
        sa.Column("token_digest", sa.String(length=64), nullable=False),
        sa.Column("invited_by", sa.String(length=36), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["invited_by"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_invitations_org_email",
        "invitations",
        ["organization_id", "email"],
        unique=False,
    )
    op.create_index(
        "ix_invitations_token_digest", "invitations", ["token_digest"], unique=True
    )

    # 2. Add last_seen_at to user_sessions for activity tracking
    op.add_column(
        "user_sessions",
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
    )

    # 3. Add status column to organization_members for suspension capability
    op.add_column(
        "organization_members",
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="active",
            nullable=False,
        ),
    )


def downgrade() -> None:
    """Revert Phase 3 identity and security changes."""
    # Remove new columns
    op.drop_column("organization_members", "status")
    op.drop_column("user_sessions", "last_seen_at")

    # Drop invitations table and indexes
    op.drop_index("ix_invitations_token_digest", table_name="invitations")
    op.drop_index("ix_invitations_org_email", table_name="invitations")
    op.drop_table("invitations")
