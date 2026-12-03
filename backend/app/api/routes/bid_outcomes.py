"""
Bid Submissions, Outcomes & Closed-Loop Learning API Routes.
Manages the 14-stage bid lifecycle, cryptographic submission receipts, and statistical learning.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import (
    resolve_organization,
    resolve_outcome,
    resolve_recommendation,
    resolve_submission,
    resolve_tender,
)
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.session import get_db
from backend.app.services.amendment_service import AmendmentService
from backend.app.services.bid_outcome_service import BidOutcomeService

router = APIRouter(tags=["Bid Submissions & Outcomes"])


class RecordSubmissionRequest(BaseModel):
    final_bid_amount: float = Field(..., gt=0.0)
    currency: str = "USD"
    submission_reference: Optional[str] = None
    notes: Optional[str] = None


class RecordOutcomeRequest(BaseModel):
    outcome: str = Field(..., description="won, lost, cancelled, or withdrawn")
    winning_bidder: Optional[str] = None
    winning_amount: Optional[float] = None
    our_score: Optional[float] = None
    winning_score: Optional[float] = None
    primary_loss_reason: Optional[str] = None
    debrief_notes: Optional[str] = None
    win_factors: Optional[List[str]] = None
    outcome_source: str = "human_entered"
    source_reference: Optional[str] = None
    currency: str = "USD"
    change_reason: str = "Outcome correction"


@router.post("/tenders/{tender_id}/submissions", status_code=status.HTTP_201_CREATED)
def submit_bid(
    tender_id: str,
    payload: RecordSubmissionRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.APPROVER)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        resolve_tender(db, principal, tender_id)
    gate = AmendmentService().check_submission_gate(db, tender_id)
    if not gate["ready_for_submission"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Submission blocked: unacknowledged critical tender amendment(s) exist.",
        )
    org_id = principal.org_id if isinstance(principal, Principal) else ""
    user_id = principal.user_id if isinstance(principal, Principal) else None
    svc = BidOutcomeService()
    try:
        sub = svc.record_bid_submission(
            db=db,
            tender_id=tender_id,
            organization_id=org_id,
            final_bid_amount=payload.final_bid_amount,
            currency=payload.currency,
            submitted_by_user_id=user_id,
            submission_reference=payload.submission_reference,
            notes=payload.notes,
        )
        return {
            "status": "success",
            "message": "Human-attested external submission evidence recorded (TenderForge does not transmit bids automatically).",
            "submission": {
                "id": sub.id,
                "tender_id": sub.tender_id,
                "submission_reference": sub.submission_reference,
                "lifecycle_stage": sub.lifecycle_stage,
                "final_bid_amount": sub.final_bid_amount,
                "currency": sub.currency,
                "submission_receipt_hash": sub.submission_receipt_hash,
                "submitted_at": sub.submitted_at.isoformat(),
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/submissions")
def list_submissions(
    organization_id: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = organization_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and org_id:
        resolve_organization(db, principal, org_id)
    if not org_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="organization_id is required.")
    skp = skip if isinstance(skip, int) else 0
    lmt = limit if isinstance(limit, int) else 50
    svc = BidOutcomeService()
    submissions = svc.list_submissions(db, org_id, skip=skp, limit=lmt)
    return {
        "count": len(submissions),
        "submissions": [
            {
                "id": s.id,
                "tender_id": s.tender_id,
                "submission_reference": s.submission_reference,
                "lifecycle_stage": s.lifecycle_stage,
                "final_bid_amount": s.final_bid_amount,
                "currency": s.currency,
                "submission_receipt_hash": s.submission_receipt_hash,
                "has_outcome": bool(s.outcome),
                "outcome": s.outcome.outcome if s.outcome else None,
                "submitted_at": s.submitted_at.isoformat(),
            }
            for s in submissions
        ],
    }


@router.post("/submissions/{submission_id}/outcome")
def record_outcome(
    submission_id: str,
    payload: RecordOutcomeRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        resolve_submission(db, principal, submission_id)
    svc = BidOutcomeService()
    try:
        record = svc.record_bid_outcome(
            db=db,
            submission_id=submission_id,
            outcome=payload.outcome,
            winning_bidder=payload.winning_bidder,
            winning_amount=payload.winning_amount,
            our_score=payload.our_score,
            winning_score=payload.winning_score,
            primary_loss_reason=payload.primary_loss_reason,
            debrief_notes=payload.debrief_notes,
            win_factors=payload.win_factors,
            outcome_source=payload.outcome_source,
            source_reference=payload.source_reference,
            entered_by_user_id=principal.user_id if isinstance(principal, Principal) else None,
            currency=payload.currency,
            change_reason=payload.change_reason,
        )
        return {
            "status": "success",
            "message": f"Bid outcome recorded as '{record.outcome}'.",
            "outcome": {
                "id": record.id,
                "submission_id": record.submission_id,
                "tender_id": record.tender_id,
                "outcome": record.outcome,
                "winning_bidder": record.winning_bidder,
                "primary_loss_reason": record.primary_loss_reason,
                "win_factors": record.win_factors,
                "recorded_at": record.recorded_at.isoformat(),
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/analytics/bid-learning")
def get_bid_learning_analytics(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = organization_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and org_id:
        resolve_organization(db, principal, org_id)
    if not org_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="organization_id is required.")
    svc = BidOutcomeService()
    return svc.get_closed_loop_learning(db, org_id)


class DebriefRequest(BaseModel):
    commercial_notes: Optional[str] = None
    technical_notes: Optional[str] = None
    compliance_notes: Optional[str] = None
    organizational_notes: Optional[str] = None
    process_notes: Optional[str] = None
    structured_scores: Optional[Dict[str, float]] = None


class VerifyOutcomeRequest(BaseModel):
    source_reference: Optional[str] = None
    supporting_evidence_id: Optional[str] = None


class ReviewRecommendationRequest(BaseModel):
    decision: str = Field(..., description="approved or rejected")
    notes: Optional[str] = None


@router.get("/submissions/{submission_id}/outcome")
def get_submission_outcome(
    submission_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    sub = resolve_submission(db, principal, submission_id)
    if not sub.outcome:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No outcome recorded.")
    o = sub.outcome
    return {
        "status": "success",
        "outcome": {
            "id": o.id,
            "outcome": o.outcome,
            "verification_status": o.verification_status,
            "outcome_source": o.outcome_source,
            "source_reference": o.source_reference,
            "recorded_at": o.recorded_at.isoformat(),
        },
    }


@router.get("/outcomes/{outcome_id}/history")
def get_outcome_history(
    outcome_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    resolve_outcome(db, principal, outcome_id)
    revs = BidOutcomeService().get_outcome_history(db, outcome_id)
    return {
        "status": "success",
        "revisions": [
            {
                "id": r.id,
                "revision_number": r.revision_number,
                "previous_values": r.previous_values,
                "new_values": r.new_values,
                "change_reason": r.change_reason,
                "changed_at": r.changed_at.isoformat(),
            }
            for r in revs
        ],
    }


@router.post("/outcomes/{outcome_id}/verify")
def verify_outcome(
    outcome_id: str,
    payload: VerifyOutcomeRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.REVIEWER)),
) -> Dict[str, Any]:
    resolve_outcome(db, principal, outcome_id)
    try:
        rec = BidOutcomeService().verify_outcome(
            db=db,
            outcome_id=outcome_id,
            verified_by_user_id=principal.user_id if isinstance(principal, Principal) else "reviewer",
            source_reference=payload.source_reference,
            supporting_evidence_id=payload.supporting_evidence_id,
        )
        return {"status": "success", "id": rec.id, "verification_status": rec.verification_status}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/outcomes/{outcome_id}/debrief")
def record_outcome_debrief(
    outcome_id: str,
    payload: DebriefRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    resolve_outcome(db, principal, outcome_id)
    try:
        debrief = BidOutcomeService().record_debrief(
            db=db,
            outcome_id=outcome_id,
            user_id=principal.user_id if isinstance(principal, Principal) else None,
            commercial_notes=payload.commercial_notes,
            technical_notes=payload.technical_notes,
            compliance_notes=payload.compliance_notes,
            organizational_notes=payload.organizational_notes,
            process_notes=payload.process_notes,
            structured_scores=payload.structured_scores,
        )
        return {
            "status": "success",
            "debrief_id": debrief.id,
            "missing_dimensions": debrief.missing_dimensions,
        }
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/analytics/learning-recommendations/generate", status_code=status.HTTP_201_CREATED)
def generate_learning_recommendations(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    org_id = organization_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and org_id:
        resolve_organization(db, principal, org_id)
    if not org_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="organization_id is required.")
    created = BidOutcomeService().generate_learning_recommendations(db, org_id)
    return {
        "status": "success",
        "created_count": len(created),
        "recommendations": [
            {
                "id": r.id,
                "pattern_category": r.pattern_category,
                "recommendation_text": r.recommendation_text,
                "sample_size": r.sample_size,
                "reliability_notice": r.reliability_notice,
                "status": r.status,
            }
            for r in created
        ],
    }


@router.get("/analytics/learning-recommendations")
def list_learning_recommendations(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    from backend.app.infrastructure.database.models import BidLearningRecommendation

    org_id = organization_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and org_id:
        resolve_organization(db, principal, org_id)
    if not org_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="organization_id is required.")
    recs = (
        db.query(BidLearningRecommendation)
        .filter(BidLearningRecommendation.organization_id == org_id)
        .order_by(BidLearningRecommendation.created_at.desc())
        .all()
    )
    return {
        "status": "success",
        "recommendations": [
            {
                "id": r.id,
                "pattern_category": r.pattern_category,
                "recommendation_text": r.recommendation_text,
                "sample_size": r.sample_size,
                "reliability_notice": r.reliability_notice,
                "status": r.status,
            }
            for r in recs
        ],
    }


@router.post("/learning-recommendations/{recommendation_id}/review")
def review_learning_recommendation(
    recommendation_id: str,
    payload: ReviewRecommendationRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.APPROVER)),
) -> Dict[str, Any]:
    resolve_recommendation(db, principal, recommendation_id)
    try:
        rec = BidOutcomeService().review_learning_recommendation(
            db=db,
            recommendation_id=recommendation_id,
            user_id=principal.user_id if isinstance(principal, Principal) else "approver",
            decision=payload.decision,
            notes=payload.notes,
        )
        return {"status": "success", "id": rec.id, "recommendation_status": rec.status}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
