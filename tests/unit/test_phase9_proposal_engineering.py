"""Phase 9 Proposal Engineering, Requirement Coverage, and Revision Governance Tests."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import (
    Organization,
    Proposal,
    ProposalSection,
    Tender,
    TenderRequirement,
    Workspace,
)
from backend.app.services.proposal_revision_service import ProposalRevisionService


def test_requirement_coverage_and_approval_invalidation(db_session: Session):
    org = Organization(id=str(uuid4()), name="Phase9 Org", slug=f"p9-{uuid4().hex[:6]}")
    db_session.add(org)
    db_session.flush()
    ws = Workspace(id=str(uuid4()), organization_id=org.id, name="Phase9 WS")
    db_session.add(ws)
    db_session.flush()
    tender = Tender(workspace_id=ws.id, title="Phase9 Tender", reference_number="P9-001")
    db_session.add(tender)
    db_session.flush()

    req1 = TenderRequirement(
        tender_id=tender.id,
        category="technical",
        classification="mandatory",
        description="Provide encryption at rest using AES-256.",
        source_excerpt="AES-256 encryption mandatory",
    )
    req2 = TenderRequirement(
        tender_id=tender.id,
        category="eligibility",
        classification="mandatory",
        description="Must hold FedRAMP High authorization.",
        source_excerpt="FedRAMP High required",
    )
    db_session.add_all([req1, req2])
    db_session.flush()

    prop = Proposal(tender_id=tender.id, title="P9 Proposal", status="approved", current_version=1)
    db_session.add(prop)
    db_session.flush()
    sec = ProposalSection(
        proposal_id=prop.id,
        section_number="1.0",
        title="Security Architecture",
        content="We implement encryption at rest using AES-256 across all storage tiers.",
    )
    db_session.add(sec)
    db_session.commit()

    rev_svc = ProposalRevisionService(db_session)
    cov = rev_svc.analyze_requirement_coverage(prop.id)
    assert cov["total_requirements"] == 2
    assert cov["covered_count"] == 1
    assert cov["uncovered_mandatory_count"] == 1
    assert cov["uncovered_mandatory_requirements"][0]["id"] == req2.id

    # Updating a section must invalidate prior approval
    _sec, invalidated = rev_svc.update_section_with_invalidation(
        proposal_id=prop.id,
        section_number="1.0",
        new_content="Updated content with FedRAMP High and AES-256 encryption.",
        author_id="author-1",
    )
    assert invalidated is True
    db_session.refresh(prop)
    assert prop.status == "drafting"
