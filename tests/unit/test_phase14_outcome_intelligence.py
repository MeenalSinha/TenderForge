"""Phase 14 Unit Tests: Outcome Provenance, Revisions, Debriefs, & Learning Governance."""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import Organization, Tender, Workspace
from backend.app.services.bid_outcome_service import BidOutcomeService


def _seed_submission(db: Session):
    org = Organization(id=str(uuid4()), name="P14 Org", slug=f"p14-{uuid4().hex[:6]}")
    db.add(org)
    db.flush()
    ws = Workspace(id=str(uuid4()), organization_id=org.id, name="P14 WS")
    db.add(ws)
    db.flush()
    tender = Tender(workspace_id=ws.id, title="P14 Tender", reference_number="P14-001")
    db.add(tender)
    db.commit()
    svc = BidOutcomeService()
    sub = svc.record_bid_submission(db, tender.id, org.id, final_bid_amount=250000.0, currency="USD", submitted_by_user_id="u1")
    return org, tender, sub


def test_outcome_validation_provenance_revision_history_and_debrief(db_session: Session):
    org, _t, sub = _seed_submission(db_session)
    svc = BidOutcomeService()

    with pytest.raises(ValueError, match="Invalid outcome"):
        svc.record_bid_outcome(db_session, sub.id, outcome="invalid_state")

    with pytest.raises(ValueError, match="Invalid ISO currency"):
        svc.record_bid_outcome(db_session, sub.id, outcome="lost", currency="123")

    rec = svc.record_bid_outcome(
        db=db_session,
        submission_id=sub.id,
        outcome="lost",
        winning_bidder="Competitor X",
        winning_amount=230000.0,
        primary_loss_reason="pricing_uncompetitive",
        outcome_source="human_entered",
        entered_by_user_id="u1",
    )
    assert rec.verification_status == "unverified"
    assert rec.our_amount_decimal == "250000.00"

    # Correction creates append-only BidOutcomeRevision
    svc.record_bid_outcome(
        db=db_session,
        submission_id=sub.id,
        outcome="won",
        winning_bidder="Our Org",
        winning_amount=250000.0,
        outcome_source="official_award_notice",
        source_reference="AWARD-2026-99",
        entered_by_user_id="u2",
        change_reason="Official award notice corrected initial entry",
    )
    history = svc.get_outcome_history(db_session, rec.id)
    assert len(history) == 1
    assert history[0].previous_values["outcome"] == "lost"
    assert history[0].new_values["outcome"] == "won"

    verified = svc.verify_outcome(db_session, rec.id, verified_by_user_id="rev-1", source_reference="AWARD-2026-99")
    assert verified.verification_status == "verified_official"

    debrief = svc.record_debrief(
        db_session,
        rec.id,
        user_id="u1",
        commercial_notes="Competitive pricing",
        technical_notes="Strong SLA",
    )
    assert "compliance" in debrief.missing_dimensions
    assert "commercial" not in debrief.missing_dimensions


def test_learning_recommendations_respect_sample_threshold_and_human_review(db_session: Session):
    org, _t, sub = _seed_submission(db_session)
    svc = BidOutcomeService()
    svc.record_bid_outcome(db_session, sub.id, outcome="lost", primary_loss_reason="pricing_uncompetitive")

    recs = svc.generate_learning_recommendations(db_session, org.id)
    assert len(recs) == 1
    assert recs[0].status == "pending_review"
    assert "Insufficient sample size" in recs[0].reliability_notice

    reviewed = svc.review_learning_recommendation(db_session, recs[0].id, user_id="approver-1", decision="approved", notes="Valid insight")
    assert reviewed.status == "approved"
