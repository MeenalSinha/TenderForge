"""Bid Readiness Assessment Engine (Phase 13)."""

from __future__ import annotations

from datetime import datetime, timezone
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
    ProposalRevision,
    Tender,
    TenderDocument,
    Workspace,
)
from backend.app.services.amendment_service import AmendmentService
from backend.app.services.proposal_revision_service import ProposalRevisionService


class BidReadinessService:
    """Deterministic, version-specific bid readiness assessment engine."""

    POLICY_VERSION = "1.1.0"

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

        # 1. Eligibility Gate Check (never fail-open on missing evaluation)
        latest_eval = (
            db.query(BidEvaluation)
            .filter(BidEvaluation.tender_id == tender_id)
            .order_by(BidEvaluation.created_at.desc())
            .first()
        )
        if not latest_eval:
            msg = "Missing mandatory eligibility evaluation (no BidEvaluation record exists)."
            failed.append({"domain": "eligibility", "reason": msg})
            blocking_reasons.append(msg)
        elif not latest_eval.eligibility_gates_passed:
            msg = "Mandatory eligibility gate(s) failed in bid evaluation."
            failed.append({"domain": "eligibility", "reason": msg, "ref": latest_eval.id})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "eligibility", "detail": f"Eligibility gates passed (eval {latest_eval.id})."})

        # 2. Document Processing Check
        tender_docs = db.query(TenderDocument).filter(TenderDocument.tender_id == tender_id).all()
        doc_ids = [td.document_id for td in tender_docs]
        meta = tender.metadata_json or {}
        requires_docs = bool(meta.get("requires_documents", False)) or len(tender.requirements) > 0
        if not doc_ids:
            if requires_docs:
                msg = "No tender documents uploaded, but tender requires supporting documents."
                failed.append({"domain": "documents", "reason": msg})
                blocking_reasons.append(msg)
            else:
                warnings.append({"domain": "documents", "reason": "No tender documents linked (none explicitly required)."})
        else:
            unparsed_docs = (
                db.query(Document)
                .filter(Document.id.in_(doc_ids), Document.processing_status != "parsed")
                .all()
            )
            pending_jobs = (
                db.query(ProcessingJob)
                .filter(
                    ProcessingJob.document_id.in_(doc_ids),
                    ProcessingJob.status.in_(["queued", "in_progress", "failed"]),
                )
                .all()
            )
            if unparsed_docs or pending_jobs:
                msg = "One or more linked tender documents are not in 'parsed' state or have incomplete/failed jobs."
                failed.append({"domain": "documents", "reason": msg})
                blocking_reasons.append(msg)
            else:
                passed.append({"domain": "documents", "detail": f"{len(doc_ids)} linked document(s) parsed."})

        # 3. Evidence & Claim Lineage Check (detect dangling, cross-org, expired, or revoked evidence)
        lineages = db.query(ClaimLineage).filter(ClaimLineage.proposal_id == proposal.id).all()
        invalid_claims = [lin for lin in lineages if lin.approval_status == "invalidated"]
        bad_evidence: List[str] = []
        missing_evidence: List[str] = []
        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        for lin in lineages:
            if lin.evidence_id:
                ev = db.query(CompanyEvidence).filter(CompanyEvidence.id == lin.evidence_id).first()
                if not ev:
                    missing_evidence.append(lin.evidence_id)
                elif ev.organization_id != ws.organization_id:
                    bad_evidence.append(ev.id)
                elif ev.status in ("revoked", "expired", "pending_verification"):
                    bad_evidence.append(ev.id)
                elif ev.expiry_date is not None and ev.expiry_date < now_utc:
                    bad_evidence.append(ev.id)
        if invalid_claims or bad_evidence or missing_evidence:
            msg = "Proposal relies on missing, cross-tenant, revoked, expired, or invalidated evidence."
            failed.append(
                {
                    "domain": "evidence",
                    "reason": msg,
                    "bad_evidence_ids": bad_evidence,
                    "missing_evidence_ids": missing_evidence,
                }
            )
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "evidence", "detail": f"{len(lineages)} claim lineage(s) valid."})

        # 4. Proposal Quality, Coverage & Approval Check
        if proposal.status != "approved":
            msg = f"Proposal status is '{proposal.status}' (must be 'approved')."
            failed.append({"domain": "proposal", "reason": msg, "proposal_id": proposal.id})
            blocking_reasons.append(msg)
        elif len(proposal.sections) == 0:
            msg = "Proposal has no sections and cannot be packaged."
            failed.append({"domain": "proposal", "reason": msg, "proposal_id": proposal.id})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "proposal", "detail": f"Proposal v{proposal.current_version} approved."})

        latest_rev = (
            db.query(ProposalRevision)
            .filter(ProposalRevision.proposal_id == proposal.id)
            .order_by(ProposalRevision.version_number.desc(), ProposalRevision.created_at.desc())
            .first()
        )
        qc = (
            db.query(ProposalQualityCheck)
            .filter(ProposalQualityCheck.proposal_id == proposal.id)
            .order_by(ProposalQualityCheck.created_at.desc())
            .first()
        )
        if qc and (qc.placeholder_count > 0 or not qc.passed or qc.broken_references_count > 0):
            msg = f"Proposal quality check failed (placeholders={qc.placeholder_count}, broken_refs={qc.broken_references_count})."
            failed.append({"domain": "proposal_quality", "reason": msg})
            blocking_reasons.append(msg)
        elif qc and latest_rev and qc.created_at < latest_rev.created_at:
            warnings.append({"domain": "proposal_quality", "reason": "Quality check precedes latest proposal revision."})
        elif not qc:
            warnings.append({"domain": "proposal_quality", "reason": "No quality check recorded yet."})
        else:
            passed.append({"domain": "proposal_quality", "detail": f"Quality check passed ({qc.id})."})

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
        requires_fin = bool(meta.get("requires_financial_proposal", False)) or (tender.estimated_value is not None)
        if fin:
            item_sum = sum((Decimal(it.line_total or "0.00") for it in fin.line_items), Decimal("0.00"))
            subtotal_dec = Decimal(fin.subtotal or "0.00")
            currency_mismatch = bool(tender.currency and fin.currency and fin.currency != tender.currency)
            if fin.validation_errors or item_sum != subtotal_dec or currency_mismatch:
                msg = "Financial BOQ has validation errors, currency mismatch, or subtotal reconciliation mismatch."
                failed.append({"domain": "financial", "reason": msg, "financial_proposal_id": fin.id})
                blocking_reasons.append(msg)
            else:
                passed.append({"domain": "financial", "detail": f"BOQ reconciled ({fin.currency} {fin.total_price})."})
        elif requires_fin:
            msg = "Financial proposal is required for this tender but none is attached."
            failed.append({"domain": "financial", "reason": msg})
            blocking_reasons.append(msg)
        else:
            warnings.append({"domain": "financial", "reason": "No financial proposal attached."})

        # 6. Risk Governance Check
        open_high_risks = (
            db.query(BidRisk)
            .filter(
                BidRisk.tender_id == tender_id,
                BidRisk.risk_level == "High",
                BidRisk.status.in_(["Open", "Escalated"]),
            )
            .all()
        )
        if open_high_risks:
            msg = f"{len(open_high_risks)} High-severity risk(s) remain Open/Escalated without mitigation/acceptance."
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

        # 8. Human Approvals & Tasks Check (version-bound to current proposal revision)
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
        elif latest_rev and approval.created_at < latest_rev.created_at:
            msg = f"Human approval ({approval.id}) is stale (recorded before latest proposal revision v{latest_rev.version_number})."
            failed.append({"domain": "approvals", "reason": msg, "approval_id": approval.id})
            blocking_reasons.append(msg)
        elif approval.user_role not in ("Approver", "Admin"):
            msg = f"Approval signer role '{approval.user_role}' is not authorized to sign off final bid."
            failed.append({"domain": "approvals", "reason": msg, "approval_id": approval.id})
            blocking_reasons.append(msg)
        else:
            passed.append({"domain": "approvals", "detail": f"Human approval recorded ({approval.id})."})

        open_tasks = (
            db.query(HumanTask)
            .filter(
                HumanTask.tender_id == tender_id,
                HumanTask.organization_id == ws.organization_id,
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
                "evaluation_id": latest_eval.id if latest_eval else None,
                "approval_id": approval.id if approval else None,
                "financial_proposal_id": fin.id if fin else None,
                "quality_check_id": qc.id if qc else None,
            },
            policy_version=self.POLICY_VERSION,
            assessed_by_user_id=assessed_by_user_id,
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
        return assessment
