"""
Bid Lifecycle, Submission Verification & Closed-Loop Learning Service.
Tracks the 14-stage bid lifecycle, issues cryptographic submission receipts,
records tender outcomes, and runs statistical closed-loop learning.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import desc
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.infrastructure.database.models import (
    BidDebrief,
    BidLearningRecommendation,
    BidOutcomeRecord,
    BidOutcomeRevision,
    BidSubmissionRecord,
    Tender,
    generate_uuid,
)

logger = get_logger(__name__)


class BidOutcomeService:
    """Manages formal bid submissions, outcome debriefs, and closed-loop statistical learning."""

    LIFECYCLE_STAGES = [
        "identified",
        "evaluating_opportunity",
        "bid_approved",
        "no_bid_archived",
        "team_mobilized",
        "compliance_underway",
        "proposal_drafting",
        "internal_review",
        "final_executive_signoff",
        "submitted_to_buyer",
        "clarification_phase",
        "under_buyer_evaluation",
        "awarded_won",
        "lost_or_cancelled",
    ]

    @staticmethod
    def generate_submission_receipt(
        tender_id: str,
        organization_id: str,
        amount: float,
        timestamp: datetime,
        user_id: Optional[str] = None,
    ) -> str:
        raw = f"{tender_id}:{organization_id}:{amount:.2f}:{timestamp.isoformat()}:{user_id or 'anon'}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def record_bid_submission(
        self,
        db: Session,
        tender_id: str,
        organization_id: str,
        final_bid_amount: float,
        currency: str = "USD",
        submitted_by_user_id: Optional[str] = None,
        submission_reference: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> BidSubmissionRecord:
        tender = db.query(Tender).filter(Tender.id == tender_id).first()
        if not tender:
            raise ValueError(f"Tender '{tender_id}' not found.")

        now = datetime.now(timezone.utc)
        receipt_hash = self.generate_submission_receipt(
            tender_id=tender_id,
            organization_id=organization_id,
            amount=final_bid_amount,
            timestamp=now,
            user_id=submitted_by_user_id,
        )

        ref_no = submission_reference or f"SUB-{now.strftime('%Y%m%d')}-{generate_uuid()[:6].upper()}"

        submission = BidSubmissionRecord(
            tender_id=tender_id,
            organization_id=organization_id,
            lifecycle_stage="submitted_to_buyer",
            submission_reference=ref_no,
            submitted_by_user_id=submitted_by_user_id,
            submitted_at=now,
            final_bid_amount=final_bid_amount,
            currency=currency,
            submission_receipt_hash=receipt_hash,
            verification_status="submitted",
            notes=notes,
        )
        db.add(submission)

        # Advance tender status
        tender.status = "submitted"
        db.commit()
        db.refresh(submission)
        return submission

    def record_bid_outcome(
        self,
        db: Session,
        submission_id: str,
        outcome: str,  # won, lost, cancelled, withdrawn
        winning_bidder: Optional[str] = None,
        winning_amount: Optional[float] = None,
        our_score: Optional[float] = None,
        winning_score: Optional[float] = None,
        primary_loss_reason: Optional[str] = None,
        debrief_notes: Optional[str] = None,
        win_factors: Optional[List[str]] = None,
        outcome_source: str = "human_entered",
        source_reference: Optional[str] = None,
        entered_by_user_id: Optional[str] = None,
        currency: str = "USD",
        change_reason: str = "Outcome correction",
    ) -> BidOutcomeRecord:
        sub = db.query(BidSubmissionRecord).filter(BidSubmissionRecord.id == submission_id).first()
        if not sub:
            raise ValueError(f"Bid submission '{submission_id}' not found.")

        norm_outcome = outcome.lower()
        if norm_outcome not in ("won", "lost", "cancelled", "withdrawn"):
            raise ValueError(
                f"Invalid outcome '{outcome}'. Expected 'won', 'lost', 'cancelled', or 'withdrawn'."
            )

        norm_currency = (currency or "USD").strip().upper()
        if len(norm_currency) != 3 or not norm_currency.isalpha():
            raise ValueError(f"Invalid ISO currency code '{currency}'.")

        if winning_amount is not None and winning_amount < 0:
            raise ValueError("winning_amount cannot be negative.")
        for label, sc in (("our_score", our_score), ("winning_score", winning_score)):
            if sc is not None and (sc < 0.0 or sc > 100.0):
                raise ValueError(f"{label} must be between 0 and 100.")

        our_dec = str(Decimal(str(sub.final_bid_amount)).quantize(Decimal("0.01")))
        win_dec = (
            str(Decimal(str(winning_amount)).quantize(Decimal("0.01")))
            if winning_amount is not None
            else None
        )

        existing_outcome = db.query(BidOutcomeRecord).filter(BidOutcomeRecord.submission_id == submission_id).first()
        if existing_outcome:
            prev_snapshot = {
                "outcome": existing_outcome.outcome,
                "winning_bidder": existing_outcome.winning_bidder,
                "winning_amount": existing_outcome.winning_amount,
                "our_score": existing_outcome.our_score,
                "winning_score": existing_outcome.winning_score,
                "primary_loss_reason": existing_outcome.primary_loss_reason,
                "debrief_notes": existing_outcome.debrief_notes,
                "verification_status": existing_outcome.verification_status,
            }
            rev_count = (
                db.query(BidOutcomeRevision)
                .filter(BidOutcomeRevision.outcome_id == existing_outcome.id)
                .count()
            )
            record = existing_outcome
            record.outcome = norm_outcome
            record.winning_bidder = winning_bidder
            record.winning_amount = winning_amount
            record.our_score = our_score
            record.winning_score = winning_score
            record.primary_loss_reason = primary_loss_reason
            record.debrief_notes = debrief_notes
            record.win_factors = win_factors or []
            record.outcome_source = outcome_source
            record.source_reference = source_reference
            record.our_amount_decimal = our_dec
            record.winning_amount_decimal = win_dec
            record.currency = norm_currency
            record.recorded_at = datetime.now(timezone.utc)
            db.add(
                BidOutcomeRevision(
                    outcome_id=record.id,
                    revision_number=rev_count + 1,
                    previous_values=prev_snapshot,
                    new_values={
                        "outcome": norm_outcome,
                        "winning_bidder": winning_bidder,
                        "winning_amount": winning_amount,
                        "primary_loss_reason": primary_loss_reason,
                    },
                    change_reason=change_reason,
                    changed_by_user_id=entered_by_user_id,
                )
            )
        else:
            record = BidOutcomeRecord(
                submission_id=sub.id,
                tender_id=sub.tender_id,
                organization_id=sub.organization_id,
                outcome=norm_outcome,
                winning_bidder=winning_bidder,
                winning_amount=winning_amount,
                our_score=our_score,
                winning_score=winning_score,
                primary_loss_reason=primary_loss_reason,
                debrief_notes=debrief_notes,
                win_factors=win_factors or [],
                outcome_source=outcome_source,
                source_reference=source_reference,
                verification_status="unverified",
                entered_by_user_id=entered_by_user_id,
                our_amount_decimal=our_dec,
                winning_amount_decimal=win_dec,
                currency=norm_currency,
                recorded_at=datetime.now(timezone.utc),
            )
            db.add(record)

        # Update lifecycle stages
        if norm_outcome == "won":
            sub.lifecycle_stage = "awarded_won"
            tender = db.query(Tender).filter(Tender.id == sub.tender_id).first()
            if tender:
                tender.status = "awarded_won"
        elif norm_outcome == "lost":
            sub.lifecycle_stage = "lost_or_cancelled"
            tender = db.query(Tender).filter(Tender.id == sub.tender_id).first()
            if tender:
                tender.status = "lost"
        else:
            sub.lifecycle_stage = "lost_or_cancelled"

        db.commit()
        db.refresh(record)
        return record

    def get_closed_loop_learning(self, db: Session, organization_id: str) -> Dict[str, Any]:
        """
        Calculates organizational win/loss metrics, loss reason distributions, and win attributions.
        Strictly enforces min_sample_size (N >= 5) before projecting statistical learning models.
        """
        outcomes = (
            db.query(BidOutcomeRecord)
            .filter(BidOutcomeRecord.organization_id == organization_id)
            .all()
        )

        total_samples = len(outcomes)
        min_threshold = settings.market_intelligence_config.get(
            "learning_engine", {}
        ).get("min_sample_size_for_statistical_projection", 5)

        won_records = [o for o in outcomes if o.outcome == "won"]
        lost_records = [o for o in outcomes if o.outcome == "lost"]
        cancelled_records = [o for o in outcomes if o.outcome == "cancelled"]

        total_won_value = sum(
            (o.submission.final_bid_amount if o.submission else 0.0) for o in won_records
        )

        win_rate = (len(won_records) / (len(won_records) + len(lost_records)) * 100.0) if (len(won_records) + len(lost_records)) > 0 else 0.0

        # Loss reason frequencies
        loss_reasons_map: Dict[str, int] = {}
        for lost_record in lost_records:
            reason = lost_record.primary_loss_reason or "unspecified_loss_reason"
            loss_reasons_map[reason] = loss_reasons_map.get(reason, 0) + 1

        top_loss_reasons = sorted(
            [{"reason": k, "count": v} for k, v in loss_reasons_map.items()],
            key=lambda x: x["count"],
            reverse=True,
        )

        # Win factor attribution
        win_factors_map: Dict[str, int] = {}
        for w in won_records:
            factors = w.win_factors or []
            for f in factors:
                win_factors_map[f] = win_factors_map.get(f, 0) + 1

        top_win_factors = sorted(
            [{"factor": k, "count": v} for k, v in win_factors_map.items()],
            key=lambda x: x["count"],
            reverse=True,
        )

        meets_threshold = total_samples >= min_threshold
        statistical_projection_message = (
            "Statistical projection model active."
            if meets_threshold
            else f"Insufficient sample size (N = {total_samples} < {min_threshold}) to project statistically reliable win patterns. Continue recording bid outcomes."
        )

        return {
            "total_recorded_outcomes": total_samples,
            "min_sample_threshold": min_threshold,
            "meets_statistical_threshold": meets_threshold,
            "projection_notice": statistical_projection_message,
            "counts": {
                "won": len(won_records),
                "lost": len(lost_records),
                "cancelled": len(cancelled_records),
            },
            "win_rate_percentage": round(win_rate, 1),
            "total_won_contract_value": round(total_won_value, 2),
            "top_loss_reasons": top_loss_reasons,
            "top_win_factors": top_win_factors,
            "outcomes_detail": [
                {
                    "submission_id": o.submission_id,
                    "tender_id": o.tender_id,
                    "outcome": o.outcome,
                    "winning_bidder": o.winning_bidder,
                    "primary_loss_reason": o.primary_loss_reason,
                    "recorded_at": o.recorded_at.isoformat(),
                }
                for o in outcomes[:20]
            ],
        }

    def list_submissions(
        self,
        db: Session,
        organization_id: str,
        skip: int = 0,
        limit: int = 50,
    ) -> List[BidSubmissionRecord]:
        return (
            db.query(BidSubmissionRecord)
            .filter(BidSubmissionRecord.organization_id == organization_id)
            .order_by(desc(BidSubmissionRecord.submitted_at))
            .offset(skip)
            .limit(limit)
            .all()
        )

    def verify_outcome(
        self,
        db: Session,
        outcome_id: str,
        verified_by_user_id: str,
        source_reference: Optional[str] = None,
    ) -> BidOutcomeRecord:
        record = db.query(BidOutcomeRecord).filter(BidOutcomeRecord.id == outcome_id).first()
        if not record:
            raise ValueError(f"Outcome '{outcome_id}' not found.")
        record.verification_status = "verified_official"
        record.verified_by_user_id = verified_by_user_id
        record.verified_at = datetime.now(timezone.utc)
        if source_reference:
            record.source_reference = source_reference
        db.commit()
        db.refresh(record)
        return record

    def get_outcome_history(self, db: Session, outcome_id: str) -> List[BidOutcomeRevision]:
        return (
            db.query(BidOutcomeRevision)
            .filter(BidOutcomeRevision.outcome_id == outcome_id)
            .order_by(BidOutcomeRevision.revision_number.asc())
            .all()
        )

    def record_debrief(
        self,
        db: Session,
        outcome_id: str,
        user_id: Optional[str],
        commercial_notes: Optional[str] = None,
        technical_notes: Optional[str] = None,
        compliance_notes: Optional[str] = None,
        organizational_notes: Optional[str] = None,
        process_notes: Optional[str] = None,
        structured_scores: Optional[Dict[str, float]] = None,
    ) -> BidDebrief:
        record = db.query(BidOutcomeRecord).filter(BidOutcomeRecord.id == outcome_id).first()
        if not record:
            raise ValueError(f"Outcome '{outcome_id}' not found.")

        dims = {
            "commercial": commercial_notes,
            "technical": technical_notes,
            "compliance": compliance_notes,
            "organizational": organizational_notes,
            "process": process_notes,
        }
        missing = [k for k, v in dims.items() if not v]

        debrief = db.query(BidDebrief).filter(BidDebrief.outcome_id == outcome_id).first()
        if debrief:
            debrief.commercial_notes = commercial_notes
            debrief.technical_notes = technical_notes
            debrief.compliance_notes = compliance_notes
            debrief.organizational_notes = organizational_notes
            debrief.process_notes = process_notes
            debrief.structured_scores = structured_scores or {}
            debrief.missing_dimensions = missing
        else:
            debrief = BidDebrief(
                outcome_id=outcome_id,
                organization_id=record.organization_id,
                commercial_notes=commercial_notes,
                technical_notes=technical_notes,
                compliance_notes=compliance_notes,
                organizational_notes=organizational_notes,
                process_notes=process_notes,
                structured_scores=structured_scores or {},
                missing_dimensions=missing,
                recorded_by_user_id=user_id,
            )
            db.add(debrief)
        db.commit()
        db.refresh(debrief)
        return debrief

    def generate_learning_recommendations(
        self,
        db: Session,
        organization_id: str,
    ) -> List[BidLearningRecommendation]:
        """Generate advisory learning recommendations without mutating policies."""
        learning = self.get_closed_loop_learning(db, organization_id)
        total = learning["total_recorded_outcomes"]
        min_thresh = learning["min_sample_threshold"]
        reliability = (
            f"Observed across N={total} outcomes (meets minimum threshold {min_thresh}). Correlation only; human review required."
            if learning["meets_statistical_threshold"]
            else f"Descriptive observation only (N={total} < {min_thresh}). Insufficient sample size for statistical generalization."
        )

        created: List[BidLearningRecommendation] = []
        for reason_item in learning["top_loss_reasons"][:3]:
            rec = BidLearningRecommendation(
                organization_id=organization_id,
                pattern_category="loss_pattern",
                recommendation_text=(
                    f"Loss reason '{reason_item['reason']}' appeared in {reason_item['count']} recorded loss(es). "
                    "Review pricing/compliance gates with human bid leadership."
                ),
                supporting_data=reason_item,
                sample_size=total,
                reliability_notice=reliability,
                status="pending_review",
            )
            db.add(rec)
            created.append(rec)
        if created:
            db.commit()
            for r in created:
                db.refresh(r)
        return created

    def review_learning_recommendation(
        self,
        db: Session,
        recommendation_id: str,
        user_id: str,
        decision: str,
        notes: Optional[str] = None,
    ) -> BidLearningRecommendation:
        if decision not in ("approved", "rejected"):
            raise ValueError("Decision must be 'approved' or 'rejected'.")
        rec = (
            db.query(BidLearningRecommendation)
            .filter(BidLearningRecommendation.id == recommendation_id)
            .first()
        )
        if not rec:
            raise ValueError("Learning recommendation not found.")
        rec.status = decision
        rec.reviewed_by_user_id = user_id
        rec.review_notes = notes
        rec.reviewed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(rec)
        return rec

