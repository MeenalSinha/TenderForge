"""
Tender Portfolio & Multi-Workspace Lifecycle Service for TenderForge.

Manages pipeline stages across the organizational tender portfolio:
Opportunity -> Qualified -> Bid Decision -> Preparation -> Review -> Approved -> Submitted -> Won / Lost / Abandoned.
Computes aggregate pipeline metrics, win rates, and deadline heatmaps.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.infrastructure.database.models import (
    BidEvaluation,
    BidOutcomeRecord,
    BidReadinessAssessment,
    HumanTask,
    Tender,
    TenderAmendment,
    WorkflowState,
    Workspace,
    utcnow,
)

logger = logging.getLogger(__name__)

PORTFOLIO_STAGES = [
    "Opportunity",
    "Qualified",
    "Bid Decision",
    "Preparation",
    "Review",
    "Approved",
    "Submitted",
    "Won",
    "Lost",
    "Abandoned",
]


class PortfolioService:
    """Manages multi-tender enterprise portfolio, stage progressions, and aggregate analytics."""

    def __init__(self, db: Optional[Session] = None) -> None:
        self.db = db

    def update_tender_stage(
        self,
        tender_id: str,
        new_stage: str,
        notes: Optional[str] = None,
        db: Optional[Session] = None,
    ) -> WorkflowState:
        """Advance or update the tender's portfolio pipeline stage."""
        session = db or self.db
        if not session:
            raise ValueError("Database session required.")

        if new_stage not in PORTFOLIO_STAGES and new_stage != "WORKSPACE_INITIALIZED":
            raise ValueError(f"Invalid stage '{new_stage}'. Must be one of {PORTFOLIO_STAGES}")

        wf = session.query(WorkflowState).filter(WorkflowState.tender_id == tender_id).first()
        if not wf:
            wf = WorkflowState(
                tender_id=tender_id,
                current_stage=new_stage,
                stage_history=[],
            )
            session.add(wf)

        history_entry = {
            "from_stage": wf.current_stage,
            "to_stage": new_stage,
            "timestamp": utcnow().isoformat(),
            "notes": notes or f"Stage transitioned to {new_stage}",
        }
        history = list(wf.stage_history or [])
        history.append(history_entry)
        wf.stage_history = history
        wf.current_stage = new_stage
        wf.updated_at = utcnow()

        # Update tender status as well
        tender = session.query(Tender).filter(Tender.id == tender_id).first()
        if tender:
            tender.status = new_stage.lower().replace(" ", "_")
            tender.updated_at = utcnow()

        session.commit()
        session.refresh(wf)
        return wf

    def get_portfolio_overview(
        self,
        workspace_id: str,
        db: Optional[Session] = None,
    ) -> Dict[str, Any]:
        """Generate high-level executive portfolio metrics and pipeline distribution."""
        session = db or self.db
        if not session:
            raise ValueError("Database session required.")

        tenders = session.query(Tender).filter(Tender.workspace_id == workspace_id).all()
        total_count = len(tenders)

        stage_counts = {s: 0 for s in PORTFOLIO_STAGES}
        total_pipeline_value = 0.0
        won_count = 0
        decided_count = 0

        tender_summaries: List[Dict[str, Any]] = []

        now = datetime.now(timezone.utc)

        for t in tenders:
            stage = "Opportunity"
            if t.workflow_state and t.workflow_state.current_stage in stage_counts:
                stage = t.workflow_state.current_stage
            elif t.status:
                for s in PORTFOLIO_STAGES:
                    if s.lower().replace(" ", "_") == t.status.lower():
                        stage = s
                        break

            stage_counts[stage] = stage_counts.get(stage, 0) + 1

            val = float(t.estimated_value or 0.0)
            if stage not in ["Won", "Lost", "Abandoned"]:
                total_pipeline_value += val

            if stage == "Won":
                won_count += 1
                decided_count += 1
            elif stage == "Lost":
                decided_count += 1

            # Deadline status
            deadline_str = None
            days_left = None
            if t.submission_deadline:
                dl = t.submission_deadline
                if dl.tzinfo is None:
                    dl = dl.replace(tzinfo=timezone.utc)
                deadline_str = dl.isoformat()
                days_left = (dl - now).days

            # Bid Decision
            latest_bid_eval = (
                session.query(BidEvaluation)
                .filter(BidEvaluation.tender_id == t.id)
                .order_by(BidEvaluation.created_at.desc())
                .first()
            )

            tender_summaries.append({
                "id": t.id,
                "reference_number": t.reference_number,
                "title": t.title,
                "issuing_authority": t.issuing_authority,
                "stage": stage,
                "estimated_value": val,
                "currency": t.currency,
                "submission_deadline": deadline_str,
                "days_remaining": days_left,
                "bid_recommendation": latest_bid_eval.recommendation if latest_bid_eval else "UNASSESSED",
                "bid_score": latest_bid_eval.overall_score if latest_bid_eval else None,
            })

        win_rate = round((won_count / decided_count * 100.0) if decided_count > 0 else 0.0, 1)

        return {
            "workspace_id": workspace_id,
            "total_tenders": total_count,
            "active_pipeline_value": round(total_pipeline_value, 2),
            "win_rate_percent": win_rate,
            "stage_distribution": stage_counts,
            "tenders": tender_summaries,
        }

    def get_organization_portfolio_intelligence(
        self,
        db: Session,
        organization_id: str,
        category: Optional[str] = None,
        buyer: Optional[str] = None,
        status_filter: Optional[str] = None,
        days: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Organization-level portfolio analytics, breakdowns, and defensible conversion summary."""
        ws_ids = [
            w.id for w in db.query(Workspace).filter(Workspace.organization_id == organization_id).all()
        ]
        q = db.query(Tender).filter(Tender.workspace_id.in_(ws_ids)) if ws_ids else None
        tenders: List[Tender] = q.all() if q is not None else []

        if days is not None and days > 0:
            cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
            tenders = [t for t in tenders if t.created_at >= cutoff]
        if category:
            tenders = [t for t in tenders if (t.procurement_category or "").lower() == category.lower()]
        if buyer:
            tenders = [t for t in tenders if (t.issuing_authority or "").lower() == buyer.lower()]
        if status_filter:
            tenders = [t for t in tenders if (t.status or "").lower() == status_filter.lower()]

        tender_ids = [t.id for t in tenders]
        tender_map = {t.id: t for t in tenders}

        pipeline_by_currency: Dict[str, Decimal] = {}
        lifecycle_counts: Dict[str, int] = {}
        active_statuses = {"draft", "analyzing", "analyzed", "in_review", "opportunity", "qualified", "preparation", "review", "approved"}
        active_bids_count = 0

        for t in tenders:
            st = (t.status or "draft").lower()
            lifecycle_counts[st] = lifecycle_counts.get(st, 0) + 1
            if st in active_statuses or st not in ("won", "lost", "cancelled", "withdrawn", "abandoned", "awarded_won"):
                active_bids_count += 1
                cur = (t.currency or "USD").upper()
                pipeline_by_currency[cur] = pipeline_by_currency.get(cur, Decimal("0.00")) + Decimal(str(t.estimated_value or 0))

        outcomes = (
            db.query(BidOutcomeRecord)
            .filter(
                BidOutcomeRecord.organization_id == organization_id,
                BidOutcomeRecord.tender_id.in_(tender_ids),
            )
            .all()
            if tender_ids
            else []
        )

        won = [o for o in outcomes if o.outcome == "won"]
        lost = [o for o in outcomes if o.outcome == "lost"]
        cancelled = [o for o in outcomes if o.outcome == "cancelled"]
        withdrawn = [o for o in outcomes if o.outcome == "withdrawn"]
        eligible_decided = len(won) + len(lost)
        verified_official_count = sum(1 for o in outcomes if o.verification_status == "verified_official")

        awarded_all_by_currency: Dict[str, Decimal] = {}
        awarded_verified_by_currency: Dict[str, Decimal] = {}
        for o in won:
            cur = (o.currency or "USD").upper()
            amt = Decimal(o.our_amount_decimal or (str(o.submission.final_bid_amount) if o.submission else "0.00"))
            awarded_all_by_currency[cur] = awarded_all_by_currency.get(cur, Decimal("0.00")) + amt
            if o.verification_status == "verified_official":
                awarded_verified_by_currency[cur] = awarded_verified_by_currency.get(cur, Decimal("0.00")) + amt

        min_thresh = settings.market_intelligence_config.get("learning_engine", {}).get(
            "min_sample_size_for_statistical_projection", 5
        )
        planning_cfg = settings.market_intelligence_config.get("portfolio_planning", {})
        small_max = Decimal(str(planning_cfg.get("small_tier_max", "100000")))
        medium_max = Decimal(str(planning_cfg.get("medium_tier_max", "1000000")))
        meets_threshold = eligible_decided >= min_thresh
        win_rate = round((len(won) / eligible_decided * 100.0) if eligible_decided > 0 else 0.0, 1)

        def _group_perf(key_fn) -> List[Dict[str, Any]]:
            groups: Dict[str, Dict[str, int]] = {}
            for o in outcomes:
                t = tender_map.get(o.tender_id)
                k = key_fn(t) if t else "unspecified"
                bucket = groups.setdefault(k, {"won": 0, "lost": 0, "cancelled": 0, "withdrawn": 0})
                if o.outcome in bucket:
                    bucket[o.outcome] += 1
            rows = []
            for k, b in groups.items():
                decided = b["won"] + b["lost"]
                rows.append({
                    "group": k,
                    **b,
                    "eligible_decided": decided,
                    "win_rate_percentage": round((b["won"] / decided * 100.0) if decided > 0 else 0.0, 1),
                })
            return sorted(rows, key=lambda r: r["eligible_decided"], reverse=True)

        def _size_tier(t: Tender) -> str:
            v = Decimal(str(t.estimated_value or "0"))
            if v <= Decimal("0"):
                return "unspecified"
            if v < small_max:
                return f"small (<{small_max})"
            if v < medium_max:
                return f"medium ({small_max}-{medium_max})"
            return f"large (>={medium_max})"

        open_tasks = (
            db.query(HumanTask)
            .filter(
                HumanTask.organization_id == organization_id,
                HumanTask.status.in_(["pending", "in_progress", "escalated"]),
            )
            .count()
        )
        unack_critical_amendments = (
            db.query(TenderAmendment)
            .filter(
                TenderAmendment.tender_id.in_(tender_ids),
                TenderAmendment.materiality == "critical",
                TenderAmendment.acknowledged_by_user_id.is_(None),
            )
            .count()
            if tender_ids
            else 0
        )
        latest_readiness = (
            db.query(BidReadinessAssessment)
            .filter(
                BidReadinessAssessment.organization_id == organization_id,
                BidReadinessAssessment.is_superseded.is_(False),
            )
            .all()
        )
        readiness_counts = {"READY": 0, "READY_WITH_WARNINGS": 0, "BLOCKED": 0}
        for r in latest_readiness:
            readiness_counts[r.overall_status] = readiness_counts.get(r.overall_status, 0) + 1

        return {
            "organization_id": organization_id,
            "filters": {"category": category, "buyer": buyer, "status": status_filter, "days": days},
            "total_tenders": len(tenders),
            "active_bids_count": active_bids_count,
            "lifecycle_distribution": lifecycle_counts,
            "pipeline_value_by_currency": {k: str(v.quantize(Decimal("0.01"))) for k, v in pipeline_by_currency.items()},
            "awarded_value_by_currency": {k: str(v.quantize(Decimal("0.01"))) for k, v in awarded_all_by_currency.items()},
            "verified_awarded_value_by_currency": {
                k: str(v.quantize(Decimal("0.01"))) for k, v in awarded_verified_by_currency.items()
            },
            "outcomes": {
                "total_recorded": len(outcomes),
                "won": len(won),
                "lost": len(lost),
                "cancelled": len(cancelled),
                "withdrawn": len(withdrawn),
                "eligible_decided": eligible_decided,
                "verified_official": verified_official_count,
                "unverified": len(outcomes) - verified_official_count,
                "win_rate_percentage": win_rate,
            },
            "breakdowns": {
                "by_category": _group_perf(lambda t: t.procurement_category or "unspecified"),
                "by_buyer": _group_perf(lambda t: t.issuing_authority or "unspecified"),
                "by_size_tier": _group_perf(_size_tier),
            },
            "readiness_and_exposure": {
                "readiness_counts": readiness_counts,
                "open_human_tasks": open_tasks,
                "unacknowledged_critical_amendments": unack_critical_amendments,
            },
            "forecasting": {
                "historical_conversion_rate_percent": win_rate,
                "eligible_sample_size": eligible_decided,
                "min_sample_threshold": min_thresh,
                "meets_statistical_threshold": meets_threshold,
                "disclosure": (
                    f"Historical descriptive conversion rate across {eligible_decided} decided bids (threshold {min_thresh}). Not a calibrated predictive guarantee."
                    if meets_threshold
                    else f"Insufficient sample size (N={eligible_decided} < {min_thresh}) for reliable conversion forecasting; descriptive counts only."
                ),
            },
        }

    def get_strategic_bid_plan(
        self,
        db: Session,
        organization_id: str,
        window_hours: int = 48,
    ) -> Dict[str, Any]:
        """Strategic bid planning: deadline conflicts, concentration warnings, and gate-safe prioritization."""
        ws_ids = [
            w.id for w in db.query(Workspace).filter(Workspace.organization_id == organization_id).all()
        ]
        tenders = db.query(Tender).filter(Tender.workspace_id.in_(ws_ids)).all() if ws_ids else []
        active = [
            t for t in tenders if (t.status or "draft").lower() not in ("won", "lost", "cancelled", "withdrawn", "abandoned", "awarded_won")
        ]

        planning_cfg = settings.market_intelligence_config.get("portfolio_planning", {})
        buyer_conc_thresh = float(planning_cfg.get("buyer_concentration_threshold", 0.5))
        cat_conc_thresh = float(planning_cfg.get("category_concentration_threshold", 0.6))

        def _norm_dt(dt: datetime) -> datetime:
            return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt

        # Deadline conflict detection (within window_hours, timezone-safe)
        deadlined = sorted(
            [t for t in active if t.submission_deadline is not None],
            key=lambda x: _norm_dt(x.submission_deadline),
        )
        conflicts: List[Dict[str, Any]] = []
        for idx in range(len(deadlined) - 1):
            t1, t2 = deadlined[idx], deadlined[idx + 1]
            diff_hours = abs((_norm_dt(t2.submission_deadline) - _norm_dt(t1.submission_deadline)).total_seconds()) / 3600.0
            if diff_hours <= window_hours:
                conflicts.append({
                    "tender_a": {"id": t1.id, "title": t1.title, "deadline": t1.submission_deadline.isoformat()},
                    "tender_b": {"id": t2.id, "title": t2.title, "deadline": t2.submission_deadline.isoformat()},
                    "gap_hours": round(diff_hours, 1),
                })

        # Concentration warnings
        concentration_warnings: List[str] = []
        if len(active) >= 2:
            buyer_counts: Dict[str, int] = {}
            cat_counts: Dict[str, int] = {}
            for t in active:
                if t.issuing_authority:
                    buyer_counts[t.issuing_authority] = buyer_counts.get(t.issuing_authority, 0) + 1
                if t.procurement_category:
                    cat_counts[t.procurement_category] = cat_counts.get(t.procurement_category, 0) + 1
            for b, cnt in buyer_counts.items():
                if cnt / len(active) > buyer_conc_thresh:
                    concentration_warnings.append(f"Buyer concentration: {cnt}/{len(active)} active bids target '{b}'.")
            for c, cnt in cat_counts.items():
                if cnt / len(active) > cat_conc_thresh:
                    concentration_warnings.append(f"Category concentration: {cnt}/{len(active)} active bids in '{c}'.")

        # Gate-preserving prioritization (eligibility_gates_passed MUST outrank failed gates)
        prioritized: List[Dict[str, Any]] = []
        for t in active:
            ev = (
                db.query(BidEvaluation)
                .filter(BidEvaluation.tender_id == t.id)
                .order_by(BidEvaluation.created_at.desc())
                .first()
            )
            gates_passed = bool(ev.eligibility_gates_passed) if ev else False
            score = float(ev.overall_score) if ev else 0.0
            prioritized.append({
                "tender_id": t.id,
                "title": t.title,
                "status": t.status,
                "estimated_value": float(t.estimated_value or 0.0),
                "currency": t.currency,
                "eligibility_gates_passed": gates_passed,
                "evaluation_score": score if gates_passed else 0.0,
                "recommendation": ev.recommendation if ev else "UNASSESSED",
            })
        prioritized.sort(key=lambda r: (r["eligibility_gates_passed"], r["evaluation_score"], r["estimated_value"]), reverse=True)

        open_tasks = (
            db.query(HumanTask)
            .filter(
                HumanTask.organization_id == organization_id,
                HumanTask.status.in_(["pending", "in_progress", "escalated"]),
            )
            .count()
        )
        return {
            "organization_id": organization_id,
            "active_bids_count": len(active),
            "open_workload_tasks": open_tasks,
            "deadline_conflicts": conflicts,
            "concentration_warnings": concentration_warnings,
            "prioritized_bids": prioritized,
        }
