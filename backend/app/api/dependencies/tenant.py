"""
Tenant membership resolution for multi-tenancy enforcement.

Verifies that an authenticated principal is a member of the requested
organization or workspace before granting access to tenant-scoped resources.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Union

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import (
    BidEvaluation,
    BidLearningRecommendation,
    BidOutcomeRecord,
    BidPackage,
    BidReadinessAssessment,
    BidRisk,
    BidSubmissionRecord,
    EvidenceRequirementLink,
    FinancialProposal,
    KnowledgeAsset,
    OrganizationMember,
    ProcurementSource,
    Proposal,
    ProposalOptimization,
    SourceOpportunity,
    Tender,
    TenderAmendment,
    TenderRequirement,
    Workspace,
)

if TYPE_CHECKING:
    from backend.app.core.rbac import Principal


def _extract_user_id(principal: Union["Principal", dict[str, Any]]) -> str:
    if isinstance(principal, dict):
        user_id = principal.get("user_id")
    else:
        user_id = getattr(principal, "user_id", None)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return str(user_id)


def resolve_organization(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    organization_id: str,
) -> str:
    """Verify the principal is a member of the requested organization.

    Args:
        db: Database session
        principal: Authenticated user principal (from authenticate_user)
        organization_id: Organization ID to verify membership for

    Returns:
        organization_id if valid

    Raises:
        HTTPException 404 if not a member (never 403 to avoid existence leaks)
    """
    user_id = _extract_user_id(principal)

    # Query: is principal.user_id a member of organization_id?
    member = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.user_id == user_id,
            OrganizationMember.organization_id == organization_id,
        )
        .first()
    )

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found or access denied.",
        )

    # Suspended members lose access immediately (DR-09)
    if member.status != "active":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found or access denied.",
        )

    return organization_id


def resolve_workspace(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    workspace_id: str,
) -> str:
    """Verify the principal has access to the requested workspace.

    Args:
        db: Database session
        principal: Authenticated user principal (from authenticate_user)
        workspace_id: Workspace ID to verify access for

    Returns:
        workspace_id if valid

    Raises:
        HTTPException 404 if not accessible
    """
    user_id = _extract_user_id(principal)

    # Workspace belongs to an organization; verify membership of that org
    workspace = db.query(Workspace).filter(Workspace.id == workspace_id).first()
    if not workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found.",
        )

    # Now verify user is a member of workspace.organization_id
    member = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.user_id == user_id,
            OrganizationMember.organization_id == workspace.organization_id,
        )
        .first()
    )

    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found or access denied.",
        )

    # Suspended members lose access immediately (DR-09)
    if member.status != "active":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found or access denied.",
        )

    return workspace_id


def resolve_tender(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    tender_id: str,
) -> Tender:
    """Verify the principal has access to the tender's workspace."""
    tender = db.query(Tender).filter(Tender.id == tender_id).first()
    if not tender:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tender not found.")
    resolve_workspace(db, principal, str(tender.workspace_id))
    return tender


def resolve_proposal(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    proposal_id: str,
) -> Proposal:
    """Verify the principal has access to the proposal's tender workspace."""
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proposal not found.")
    resolve_tender(db, principal, str(proposal.tender_id))
    return proposal


def resolve_financial_proposal(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    financial_proposal_id: str,
) -> FinancialProposal:
    """Verify the principal has access to the financial proposal's tender workspace."""
    fp = db.query(FinancialProposal).filter(FinancialProposal.id == financial_proposal_id).first()
    if not fp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Financial proposal not found."
        )
    resolve_tender(db, principal, str(fp.tender_id))
    return fp


def resolve_risk(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    risk_id: str,
) -> BidRisk:
    """Verify the principal has access to the risk's tender workspace."""
    risk = db.query(BidRisk).filter(BidRisk.id == risk_id).first()
    if not risk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Risk not found.")
    resolve_tender(db, principal, str(risk.tender_id))
    return risk


def resolve_prooflink(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    link_id: str,
) -> EvidenceRequirementLink:
    """Verify the principal has access to the ProofLink's tender workspace."""
    link = db.query(EvidenceRequirementLink).filter(EvidenceRequirementLink.id == link_id).first()
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ProofLink not found.")
    req = db.query(TenderRequirement).filter(TenderRequirement.id == link.requirement_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ProofLink not found.")
    resolve_tender(db, principal, str(req.tender_id))
    return link


def resolve_bid_evaluation(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    evaluation_id: str,
) -> BidEvaluation:
    """Verify the principal has access to the bid evaluation's tender workspace."""
    ev = db.query(BidEvaluation).filter(BidEvaluation.id == evaluation_id).first()
    if not ev:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Bid evaluation not found."
        )
    resolve_tender(db, principal, str(ev.tender_id))
    return ev


def resolve_optimization(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    optimization_id: str,
) -> ProposalOptimization:
    """Verify the principal has access to the optimization's proposal/tender workspace."""
    opt = db.query(ProposalOptimization).filter(ProposalOptimization.id == optimization_id).first()
    if not opt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Optimization not found."
        )
    resolve_proposal(db, principal, str(opt.proposal_id))
    return opt


def resolve_source(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    source_id: str,
) -> ProcurementSource:
    """Verify the principal belongs to the procurement source's organization."""
    src = db.query(ProcurementSource).filter(ProcurementSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Procurement source not found.")
    resolve_organization(db, principal, str(src.organization_id))
    return src


def resolve_opportunity(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    opportunity_id: str,
) -> SourceOpportunity:
    """Verify the principal belongs to the opportunity's organization."""
    opp = db.query(SourceOpportunity).filter(SourceOpportunity.id == opportunity_id).first()
    if not opp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found.")
    resolve_organization(db, principal, str(opp.organization_id))
    return opp


def resolve_amendment(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    amendment_id: str,
) -> TenderAmendment:
    """Verify the principal has access to the amendment's tender workspace."""
    am = db.query(TenderAmendment).filter(TenderAmendment.id == amendment_id).first()
    if not am:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Amendment not found.")
    resolve_tender(db, principal, str(am.tender_id))
    return am


def resolve_knowledge_asset(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    asset_id: str,
) -> KnowledgeAsset:
    """Verify the principal belongs to the knowledge asset's organization."""
    asset = db.query(KnowledgeAsset).filter(KnowledgeAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge asset not found.")
    resolve_organization(db, principal, str(asset.organization_id))
    return asset


def resolve_submission(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    submission_id: str,
) -> BidSubmissionRecord:
    """Verify the principal has access to the bid submission's tender workspace."""
    sub = db.query(BidSubmissionRecord).filter(BidSubmissionRecord.id == submission_id).first()
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bid submission not found.")
    resolve_tender(db, principal, str(sub.tender_id))
    return sub


def resolve_readiness_assessment(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    assessment_id: str,
) -> BidReadinessAssessment:
    """Verify the principal belongs to the readiness assessment's organization."""
    rec = db.query(BidReadinessAssessment).filter(BidReadinessAssessment.id == assessment_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Readiness assessment not found.")
    resolve_organization(db, principal, str(rec.organization_id))
    return rec


def resolve_bid_package(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    package_id: str,
) -> BidPackage:
    """Verify the principal belongs to the bid package's organization."""
    pkg = db.query(BidPackage).filter(BidPackage.id == package_id).first()
    if not pkg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bid package not found.")
    resolve_organization(db, principal, str(pkg.organization_id))
    return pkg


def resolve_outcome(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    outcome_id: str,
) -> BidOutcomeRecord:
    """Verify the principal belongs to the bid outcome's organization."""
    rec = db.query(BidOutcomeRecord).filter(BidOutcomeRecord.id == outcome_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bid outcome not found.")
    resolve_organization(db, principal, str(rec.organization_id))
    return rec


def resolve_recommendation(
    db: Session,
    principal: Union["Principal", dict[str, Any]],
    recommendation_id: str,
) -> BidLearningRecommendation:
    """Verify the principal belongs to the learning recommendation's organization."""
    rec = (
        db.query(BidLearningRecommendation)
        .filter(BidLearningRecommendation.id == recommendation_id)
        .first()
    )
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Learning recommendation not found."
        )
    resolve_organization(db, principal, str(rec.organization_id))
    return rec
