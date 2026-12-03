"""Phase 11 Amendment Monitoring, Dedup, Invalidation, and Submission Gate Tests."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import (
    HumanApproval,
    Organization,
    Proposal,
    Tender,
    Workspace,
)
from backend.app.services.amendment_service import AmendmentService


def test_critical_amendment_dedup_invalidation_and_submission_gate(db_session: Session):
    org = Organization(id=str(uuid4()), name="Phase11 Org", slug=f"p11-{uuid4().hex[:6]}")
    db_session.add(org)
    db_session.flush()
    ws = Workspace(id=str(uuid4()), organization_id=org.id, name="Phase11 WS")
    db_session.add(ws)
    db_session.flush()
    tender = Tender(workspace_id=ws.id, title="Phase11 Tender", reference_number="P11-001")
    db_session.add(tender)
    db_session.flush()
    prop = Proposal(tender_id=tender.id, title="P11 Proposal", status="approved", current_version=1)
    db_session.add(prop)
    db_session.flush()
    app = HumanApproval(
        tender_id=tender.id,
        proposal_id=prop.id,
        decision="Approved",
        user_id="u1",
        user_name="Approver",
        user_role="Approver",
        comments="Approved v1",
        signature_hash="b" * 64,
    )
    db_session.add(app)
    db_session.commit()

    svc = AmendmentService()
    am1 = svc.record_amendment(
        db=db_session,
        tender_id=tender.id,
        amendment_number="CORR-01",
        title="Deadline & Eligibility Update",
        diff_summary="Extended deadline and added SOC2 gate.",
        affected_clauses=[{"keyword": "soc2", "description": "Added SOC2"}],
        deadline_changed=True,
        eligibility_changed=True,
    )
    assert am1.materiality == "critical"
    assert am1.approval_invalidated is True

    # Duplicate amendment number is idempotent
    am_dup = svc.record_amendment(
        db=db_session,
        tender_id=tender.id,
        amendment_number="CORR-01",
        title="Duplicate",
        diff_summary="Dup",
        affected_clauses=[],
    )
    assert am_dup.id == am1.id

    db_session.refresh(prop)
    db_session.refresh(app)
    assert prop.status == "drafting"
    assert app.decision == "Changes Requested"

    # Submission gate blocked until acknowledged
    gate_before = svc.check_submission_gate(db_session, tender.id)
    assert gate_before["ready_for_submission"] is False
    assert len(gate_before["blocking_amendments"]) == 1

    svc.acknowledge_amendment(db_session, am1.id, user_id="reviewer-1", notes="Reviewed & updated")
    gate_after = svc.check_submission_gate(db_session, tender.id)
    assert gate_after["ready_for_submission"] is True
