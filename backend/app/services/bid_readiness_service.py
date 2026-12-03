"""Bid Readiness Assessment Engine (Phase 13)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.core.errors import EntityNotFoundError
from backend.app.infrastructure.database.models import (
    BidEvaluation,
    BidReadinessAssessment,
    BidRisk,
    ClaimLineage,
    CompanyEvidence,
    Document,
    FinancialProposal,
    HumanApproval,
    HumanTask,
    ProcessingJob,
    Proposal,
    ProposalQualityCheck,
    Tender,
    TenderDocument,
    Workspace,
)
from backend.app.services.amendment_service import AmendmentService
from backend.app.services.proposal_revision_service import ProposalRevisionService


class BidReadinessService:
    """Deterministic, version-specific bid readiness assessment engine."""

    POLICY_VERSION = "1.0.0"

    def assess_readiness(
        self,
        db: Session,
        tender_id: str,
        assessed_by_user_id: Optional[str] = None,
    ) -> BidReadinessAssessment:
        tender = db.query(Tender).filter(Tender.id == tender_id).first()
        if not tender:
            raise EntityNotFoundError(f"Tender '{tender_id}' not found.")

        ws = db.query(Workspace).filter(Workspace.id == tender.workspace_id).first()
        if not ws:
            raise EntityNotFoundError(f"Workspace '{tender.workspace_id}' not found.")

        proposal = (
            db.query(Proposal)
            .filter(Proposal.tender_id == tender_id)
            .order_by(Proposal.created_at.desc())
            .first()
        )
        if not proposal:
            raise EntityNotFoundError(f"No proposal found for tender '{tender_id}'.")

        passed: List[Dict[str, Any]] = []
        failed: List[Dict[str, Any]] = []
        warnings: List[Dict[str, Any]] = []
        blocking_reasons: List[str] = []

        # 1. Eligibility Gate Check
        latest_eval = (
            db.query(BidEvaluation)
            .filter(BidEvaluation.tender_id == tender_id)
            .order_by(BidEvaluation.created_at.desc())
            .first()
        )
        if latest_eval and not latest_eval.eligibility_gates_passed:
            msg = "Mandatory eligibility gate(s) failed in bid evaluation."
            failed.append({"domain": "eligibility", "reason": msg, "ref": latest_eval.id})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "eligibility", "detail": "No failed mandatory eligibility gates."})

        # 2. Document Processing Check
        tender_docs = db.query(TenderDocument).filter(TenderDocument.tender_id == tender_id).all()
        doc_ids = [td.document_id for td in tender_docs]
        unparsed_docs = (
            db.query(Document)
            .filter(Document.id.in_(doc_ids), Document.processing_status != "parsed")
            .all()
            if doc_ids
            else []
        )
        pending_jobs = (
            db.query(ProcessingJob)
            .filter(
                ProcessingJob.document_id.in_(doc_ids),
                ProcessingJob.status.in_(["queued", "in_progress", "failed"]),
            )
            .all()
            if doc_ids
            else []
        )
        if unparsed_docs or pending_jobs:
            msg = "One or more linked tender documents are not in 'parsed' state."
            failed.append({"domain": "documents", "reason": msg})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "documents", "detail": f"{len(doc_ids)} linked document(s) parsed."})

        # 3. Evidence & Claim Lineage Check
        lineages = db.query(ClaimLineage).filter(ClaimLineage.proposal_id == proposal.id).all()
        invalid_claims = [lin for lin in lineages if lin.approval_status == "invalidated"]
        bad_evidence = []
        for lin in lineages:
            if lin.evidence_id:
                ev = db.query(CompanyEvidence).filter(CompanyEvidence.id == lin.evidence_id).first()
                if ev and ev.status in ("revoked", "expired"):
                    bad_evidence.append(ev.id)
        if invalid_claims or bad_evidence:
            msg = "Proposal relies on revoked, expired, or invalidated evidence."
            failed.append({"domain": "evidence", "reason": msg, "bad_evidence_ids": bad_evidence})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "evidence", "detail": f"{len(lineages)} claim lineage(s) valid."})

        # 4. Proposal Quality, Coverage & Approval Check
        if proposal.status != "approved":
            msg = f"Proposal status is '{proposal.status}' (must be 'approved')."
            failed.append({"domain": "proposal", "reason": msg, "proposal_id": proposal.id})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "proposal", "detail": f"Proposal v{proposal.current_version} approved."})

        qc = (
            db.query(ProposalQualityCheck)
            .filter(ProposalQualityCheck.proposal_id == proposal.id)
            .order_by(ProposalQualityCheck.created_at.desc())
            .first()
        )
        if qc and qc.placeholder_count > 0:
            msg = f"Proposal contains {qc.placeholder_count} unresolved placeholder(s)."
            failed.append({"domain": "proposal_quality", "reason": msg})
            blocking_reasons.append(msg)
        elif not qc:
            warnings.append({"domain": "proposal_quality", "reason": "No quality check recorded yet."})

        cov = ProposalRevisionService(db).analyze_requirement_coverage(proposal.id, db=db)
        if cov["uncovered_mandatory_count"] > 0:
            msg = f"{cov['uncovered_mandatory_count']} mandatory requirement(s) uncovered in proposal."
            failed.append({"domain": "requirement_coverage", "reason": msg})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "requirement_coverage", "detail": "All mandatory requirements covered."})

        # 5. Financial Check
        fin = (
            db.query(FinancialProposal)
            .filter(FinancialProposal.tender_id == tender_id)
            .order_by(FinancialProposal.created_at.desc())
            .first()
        )
        if fin:
            item_sum = sum((Decimal(it.line_total or "0.00") for it in fin.line_items), Decimal("0.00"))
            if fin.validation_errors or item_sum != Decimal(fin.subtotal or "0.00"):
                msg = "Financial BOQ has validation errors or subtotal reconciliation mismatch."
                failed.append({"domain": "financial", "reason": msg, "financial_proposal_id": fin.id})
                blocking_reasons.append(msg)
            else:
                passed.append({"domain": "financial", "detail": f"BOQ reconciled ({fin.currency} {fin.total_price})."})
        else:
            warnings.append({"domain": "financial", "reason": "No financial proposal attached."})

        # 6. Risk Governance Check
        open_high_risks = (
            db.query(BidRisk)
            .filter(
                BidRisk.tender_id == tender_id,
                BidRisk.risk_level == "High",
                BidRisk.status == "Open",
            )
            .all()
        )
        if open_high_risks:
            msg = f"{len(open_high_risks)} High-severity risk(s) remain Open without mitigation/acceptance."
            failed.append({"domain": "risks", "reason": msg})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "risks", "detail": "No unmitigated Open High-severity risks."})

        # 7. Amendment Gate Check
        gate = AmendmentService().check_submission_gate(db, tender_id)
        if not gate["ready_for_submission"]:
            msg = f"{len(gate['blocking_amendments'])} unacknowledged critical amendment(s) exist."
            failed.append({"domain": "amendments", "reason": msg, "blocking": gate["blocking_amendments"]})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "amendments", "detail": "All critical amendments acknowledged."})

        # 8. Human Approvals & Tasks Check
        approval = (
            db.query(HumanApproval)
            .filter(
                HumanApproval.proposal_id == proposal.id,
                HumanApproval.decision == "Approved",
            )
            .order_by(HumanApproval.created_at.desc())
            .first()
        )
        if not approval:
            msg = "Missing valid human sign-off approval on current proposal."
            failed.append({"domain": "approvals", "reason": msg})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "approvals", "detail": f"Human approval recorded ({approval.id})."})

        open_tasks = (
            db.query(HumanTask)
            .filter(
                HumanTask.tender_id == tender_id,
                HumanTask.status.in_(["pending", "in_progress", "escalated"]),
            )
            .all()
        )
        if open_tasks:
            msg = f"{len(open_tasks)} human workflow task(s) remain incomplete."
            failed.append({"domain": "human_tasks", "reason": msg})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "human_tasks", "detail": "No incomplete human workflow tasks."})

        if failed:
            overall_status = "BLOCKED"
        elif warnings:
            overall_status = "READY_WITH_WARNINGS"
        else:
            overall_status = "READY"

        # Supersede prior assessments for this tender
        db.query(BidReadinessAssessment).filter(
            BidReadinessAssessment.tender_id == tender_id,
            BidReadinessAssessment.is_superseded.is_(False),
        ).update({"is_superseded": True})

        assessment = BidReadinessAssessment(
            tender_id=tender_id,
            organization_id=ws.organization_id,
            workspace_id=ws.id,
            proposal_id=proposal.id,
            proposal_version=proposal.current_version,
            overall_status=overall_status,
            passed_checks=passed,
            failed_checks=failed,
            warnings=warnings,
            blocking_reasons=blocking_reasons,
            source_references={
                "proposal_id": proposal.id,
                "approval_id": approval.id if approval else None,
                "financial_proposal_id": fin.id if fin else None,
            },
            policy_version=self.POLICY_VERSION,
            assessed_by_user_id=assessed_by_user_id,
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
        return assessment
