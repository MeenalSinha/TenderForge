"""Phase 6 ProofLink 2.0 & Evidence Intelligence Tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import (
    ClaimLineage,
    HumanApproval,
    Organization,
    Proposal,
    Tender,
    Workspace,
)
from backend.app.services.advanced_prooflink_service import AdvancedProofLinkService
from backend.app.services.evidence_service import EvidenceService


def _seed_org_and_proposal(db: Session):
    org = Organization(id=str(uuid4()), name="Phase6 Org", slug=f"p6-{uuid4().hex[:6]}")
    db.add(org)
    db.flush()
    ws = Workspace(id=str(uuid4()), organization_id=org.id, name="Phase6 WS")
    db.add(ws)
    db.flush()
    tender = Tender(workspace_id=ws.id, title="Phase6 Tender", reference_number="P6-001")
    db.add(tender)
    db.flush()
    prop = Proposal(tender_id=tender.id, title="Phase6 Proposal", status="approved", current_version=1)
    db.add(prop)
    db.flush()
    approval = HumanApproval(
        tender_id=tender.id,
        proposal_id=prop.id,
        decision="Approved",
        user_id="approver-1",
        user_name="Jane Approver",
        user_role="Approver",
        comments="Initial approval",
        signature_hash="a" * 64,
    )
    db.add(approval)
    db.commit()
    return org, ws, tender, prop, approval


def test_evidence_integrity_separates_content_from_authenticity(db_session: Session):
    org, ws, _t, _p, _a = _seed_org_and_proposal(db_session)
    ev_svc = EvidenceService()
    ev = ev_svc.upload_and_ingest_evidence_file(
        db=db_session,
        organization_id=org.id,
        workspace_id=ws.id,
        title="ISO 9001 Certificate",
        evidence_type="certification",
        filename="iso9001.txt",
        content=b"ISO 9001:2015 valid certificate body",
        issuer="BSI Assurance",
        reference_number="BSI-12345",
    )
    report = ev_svc.verify_evidence_integrity(db_session, ev.id)
    assert report["content_integrity_verified"] is True
    assert report["recorded_sha256"] is not None
    assert report["source_authenticity"] == "issuer_metadata_recorded"


def test_revocation_invalidates_lineage_proposal_and_approval(db_session: Session):
    org, ws, tender, prop, approval = _seed_org_and_proposal(db_session)
    ev_svc = EvidenceService()
    pl_svc = AdvancedProofLinkService(db_session)

    ev = ev_svc.register_evidence(
        db=db_session,
        organization_id=org.id,
        title="SOC 2 Type II",
        evidence_type="certification",
    )
    lin = pl_svc.record_claim_lineage(
        tender_id=tender.id,
        proposal_id=prop.id,
        evidence_id=ev.id,
        claim_text="Organization holds active SOC 2 Type II.",
        evidence_extract="SOC 2 Type II",
        approval_status="approved",
        db=db_session,
    )
    assert lin.approval_status == "approved"

    ev_svc.revoke_evidence(db_session, ev.id, reason="Certificate withdrawn")
    db_session.refresh(ev)
    db_session.refresh(lin)
    db_session.refresh(prop)
    db_session.refresh(approval)

    assert ev.status == "revoked"
    assert lin.approval_status == "invalidated"
    assert prop.status == "draft"
    assert approval.decision == "invalidated"


def test_supersession_and_expiry_invalidation(db_session: Session):
    org, ws, tender, prop, _approval = _seed_org_and_proposal(db_session)
    ev_svc = EvidenceService()
    pl_svc = AdvancedProofLinkService(db_session)

    old_ev = ev_svc.register_evidence(
        db=db_session,
        organization_id=org.id,
        title="Old Insurance Policy",
        evidence_type="insurance",
        expiry_date=datetime.now(timezone.utc) - timedelta(days=5),
    )
    new_ev = ev_svc.register_evidence(
        db=db_session,
        organization_id=org.id,
        title="New Insurance Policy",
        evidence_type="insurance",
        expiry_date=datetime.now(timezone.utc) + timedelta(days=365),
    )
    lin = pl_svc.record_claim_lineage(
        tender_id=tender.id,
        proposal_id=prop.id,
        evidence_id=old_ev.id,
        claim_text="Active liability insurance.",
        evidence_extract="Old Insurance Policy",
        approval_status="approved",
        db=db_session,
    )

    # Freshness audit marks old_ev expired and invalidates lineage
    audit = pl_svc.audit_evidence_freshness(org.id, db=db_session)
    assert audit["expired_count"] == 1
    db_session.refresh(lin)
    assert lin.approval_status == "invalidated"

    # Supersede old_ev with new_ev
    superseded = ev_svc.supersede_evidence(db_session, old_ev.id, new_ev.id)
    assert superseded.status == "superseded"
    assert superseded.extracted_data["superseded_by_id"] == new_ev.id
    assert db_session.query(ClaimLineage).filter(ClaimLineage.id == lin.id).first() is not None
