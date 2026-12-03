"""Phase 13 & 14: Bid readiness, packages, handover, outcome provenance, debriefs, and learning.

Revision ID: 009_phase13_14_finalization_outcomes
Revises: 008_phase12_workflow_notifications
Create Date: 2026-12-03
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "009_phase13_14_finalization_outcomes"
down_revision: Union[str, None] = "008_phase12_workflow_notifications"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "bid_readiness_assessments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tender_id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("proposal_id", sa.String(length=36), nullable=False),
        sa.Column("proposal_version", sa.Integer(), nullable=False),
        sa.Column("overall_status", sa.String(length=32), nullable=False),
        sa.Column("passed_checks", sa.JSON(), nullable=False),
        sa.Column("failed_checks", sa.JSON(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column("blocking_reasons", sa.JSON(), nullable=False),
        sa.Column("source_references", sa.JSON(), nullable=False),
        sa.Column("policy_version", sa.String(length=32), nullable=False, server_default="1.0.0"),
        sa.Column("is_superseded", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("assessed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["tender_id"], ["tenders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["proposal_id"], ["proposals.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bid_readiness_assessments_tender_id", "bid_readiness_assessments", ["tender_id"])
    op.create_index("ix_bid_readiness_assessments_organization_id", "bid_readiness_assessments", ["organization_id"])

    op.create_table(
        "bid_packages",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("tender_id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("workspace_id", sa.String(length=36), nullable=False),
        sa.Column("proposal_id", sa.String(length=36), nullable=False),
        sa.Column("proposal_version", sa.Integer(), nullable=False),
        sa.Column("readiness_assessment_id", sa.String(length=36), nullable=True),
        sa.Column("package_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="GENERATED"),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("archive_sha256", sa.String(length=64), nullable=False),
        sa.Column("manifest_sha256", sa.String(length=64), nullable=False),
        sa.Column("manifest_json", sa.JSON(), nullable=False),
        sa.Column("generated_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("revoked_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["tender_id"], ["tenders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["proposal_id"], ["proposals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["readiness_assessment_id"], ["bid_readiness_assessments.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bid_packages_tender_id", "bid_packages", ["tender_id"])
    op.create_index("ix_bid_packages_organization_id", "bid_packages", ["organization_id"])

    op.create_table(
        "bid_package_artifacts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("package_id", sa.String(length=36), nullable=False),
        sa.Column("artifact_name", sa.String(length=255), nullable=False),
        sa.Column("artifact_type", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("source_record_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["package_id"], ["bid_packages.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bid_package_artifacts_package_id", "bid_package_artifacts", ["package_id"])

    op.create_table(
        "bid_handover_records",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("package_id", sa.String(length=36), nullable=False),
        sa.Column("tender_id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("handed_over_by_user_id", sa.String(length=36), nullable=False),
        sa.Column("recipient_name", sa.String(length=255), nullable=False),
        sa.Column("handover_channel", sa.String(length=128), nullable=False),
        sa.Column("acknowledgement_notes", sa.Text(), nullable=True),
        sa.Column("handed_over_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["package_id"], ["bid_packages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tender_id"], ["tenders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bid_handover_records_package_id", "bid_handover_records", ["package_id"])

    with op.batch_alter_table("bid_outcome_records", schema=None) as batch_op:
        batch_op.add_column(sa.Column("outcome_source", sa.String(length=64), nullable=False, server_default="human_entered"))
        batch_op.add_column(sa.Column("source_reference", sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="unverified"))
        batch_op.add_column(sa.Column("verified_by_user_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("verified_at", sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column("entered_by_user_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("our_amount_decimal", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("winning_amount_decimal", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("currency", sa.String(length=10), nullable=False, server_default="USD"))

    op.create_table(
        "bid_outcome_revisions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("outcome_id", sa.String(length=36), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False),
        sa.Column("previous_values", sa.JSON(), nullable=False),
        sa.Column("new_values", sa.JSON(), nullable=False),
        sa.Column("change_reason", sa.Text(), nullable=False),
        sa.Column("changed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("changed_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["outcome_id"], ["bid_outcome_records.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bid_outcome_revisions_outcome_id", "bid_outcome_revisions", ["outcome_id"])

    op.create_table(
        "bid_debriefs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("outcome_id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("commercial_notes", sa.Text(), nullable=True),
        sa.Column("technical_notes", sa.Text(), nullable=True),
        sa.Column("compliance_notes", sa.Text(), nullable=True),
        sa.Column("organizational_notes", sa.Text(), nullable=True),
        sa.Column("process_notes", sa.Text(), nullable=True),
        sa.Column("structured_scores", sa.JSON(), nullable=False),
        sa.Column("missing_dimensions", sa.JSON(), nullable=False),
        sa.Column("recorded_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["outcome_id"], ["bid_outcome_records.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("outcome_id"),
    )
    op.create_index("ix_bid_debriefs_organization_id", "bid_debriefs", ["organization_id"])

    op.create_table(
        "bid_learning_recommendations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("organization_id", sa.String(length=36), nullable=False),
        sa.Column("pattern_category", sa.String(length=64), nullable=False),
        sa.Column("recommendation_text", sa.Text(), nullable=False),
        sa.Column("supporting_data", sa.JSON(), nullable=False),
        sa.Column("sample_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reliability_notice", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending_review"),
        sa.Column("reviewed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bid_learning_recommendations_organization_id", "bid_learning_recommendations", ["organization_id"])


def downgrade() -> None:
    op.drop_index("ix_bid_learning_recommendations_organization_id", table_name="bid_learning_recommendations")
    op.drop_table("bid_learning_recommendations")
    op.drop_index("ix_bid_debriefs_organization_id", table_name="bid_debriefs")
    op.drop_table("bid_debriefs")
    op.drop_index("ix_bid_outcome_revisions_outcome_id", table_name="bid_outcome_revisions")
    op.drop_table("bid_outcome_revisions")
    with op.batch_alter_table("bid_outcome_records", schema=None) as batch_op:
        batch_op.drop_column("currency")
        batch_op.drop_column("winning_amount_decimal")
        batch_op.drop_column("our_amount_decimal")
        batch_op.drop_column("entered_by_user_id")
        batch_op.drop_column("verified_at")
        batch_op.drop_column("verified_by_user_id")
        batch_op.drop_column("verification_status")
        batch_op.drop_column("source_reference")
        batch_op.drop_column("outcome_source")
    op.drop_index("ix_bid_handover_records_package_id", table_name="bid_handover_records")
    op.drop_table("bid_handover_records")
    op.drop_index("ix_bid_package_artifacts_package_id", table_name="bid_package_artifacts")
    op.drop_table("bid_package_artifacts")
    op.drop_index("ix_bid_packages_organization_id", table_name="bid_packages")
    op.drop_index("ix_bid_packages_tender_id", table_name="bid_packages")
    op.drop_table("bid_packages")
    op.drop_index("ix_bid_readiness_assessments_organization_id", table_name="bid_readiness_assessments")
    op.drop_index("ix_bid_readiness_assessments_tender_id", table_name="bid_readiness_assessments")
    op.drop_table("bid_readiness_assessments")
