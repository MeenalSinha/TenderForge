"""Phase 12 Workflow Governance, Notifications, Human Tasks, SLA Escalation & E2E Tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import Organization, Tender, Workspace
from backend.app.services.amendment_service import AmendmentService
from backend.app.services.document_service import DocumentService
from backend.app.services.evidence_service import EvidenceService
from backend.app.services.financial_service import FinancialService
from backend.app.services.notification_service import HumanTaskService, NotificationService
from backend.app.services.proposal_revision_service import ProposalRevisionService
from backend.app.services.risk_service import RiskService


def test_notifications_human_tasks_and_sla_escalation(db_session: Session):
    org_a = Organization(id=str(uuid4()), name="P12 Org A", slug=f"p12a-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="P12 Org B", slug=f"p12b-{uuid4().hex[:6]}")
    db_session.add_all([org_a, org_b])
    db_session.commit()

    # Overdue task in Org A triggers SLA escalation notification
    overdue = HumanTaskService.create_task(
        db=db_session,
        organization_id=org_a.id,
        task_type="amendment_review",
        title="Review Critical Corrigendum CORR-02",
        due_at=datetime.now(timezone.utc) - timedelta(hours=2),
    )
    escalated = HumanTaskService.escalate_overdue_tasks(db_session, org_a.id)
    assert len(escalated) == 1
    assert escalated[0].id == overdue.id
    assert escalated[0].status == "escalated"

    # Org A sees notification, Org B does not (tenant isolation)
    notifs_a = NotificationService.list_notifications(db_session, org_a.id, unread_only=True)
    notifs_b = NotificationService.list_notifications(db_session, org_b.id, unread_only=True)
    assert len(notifs_a) == 1
    assert len(notifs_b) == 0

    read = NotificationService.mark_read(db_session, notifs_a[0].id, org_a.id)
    assert read.is_read is True

    completed = HumanTaskService.complete_task(db_session, overdue.id, org_a.id)
    assert completed.status == "completed"


def test_cross_phase_4_to_12_integrated_procurement_lifecycle(db_session: Session):
    """Part 4: Verify end-to-end integration across Phases 4-12."""
    org = Organization(id=str(uuid4()), name="E2E Org", slug=f"e2e-{uuid4().hex[:6]}")
    db_session.add(org)
    db_session.flush()
    ws = Workspace(id=str(uuid4()), organization_id=org.id, name="E2E WS")
    db_session.add(ws)
    db_session.flush()
    tender = Tender(workspace_id=ws.id, title="E2E Cloud Tender", reference_number="E2E-2026")
    db_session.add(tender)
    db_session.commit()

    # Phase 4: Document upload + retrieval
    doc_svc = DocumentService()
    doc = doc_svc.upload_and_register_document(
        file_bytes=b"Mandatory ISO 27001 and 99.99% uptime SLA required.",
        original_filename="e2e_rfp.txt",
        content_type="text/plain",
        workspace_id=ws.id,
        db=db_session,
    )
    assert doc.processing_status == "parsed"

    # Phase 6: Evidence + Integrity
    ev_svc = EvidenceService()
    ev = ev_svc.upload_and_ingest_evidence_file(
        db=db_session,
        organization_id=org.id,
        workspace_id=ws.id,
        title="ISO 27001 Cert",
        evidence_type="certification",
        filename="iso27001.txt",
        content=b"ISO 27001 valid through 2028",
        issuer="BSI",
        reference_number="BSI-999",
    )
    integrity = ev_svc.verify_evidence_integrity(db_session, ev.id)
    assert integrity["content_integrity_verified"] is True

    # Phase 10: Financial BOQ + Risk
    fin_svc = FinancialService(db_session)
    fp = fin_svc.create_financial_proposal(tender_id=tender.id)
    item = fin_svc.add_line_item(fp.id, "CLD-1", "Hosting", "Cloud", "mo", "12", "1000.00")
    assert item.line_total == "12000.00"
    r_svc = RiskService(db_session)
    risk = r_svc.create_risk(tender.id, "SLA Risk", "Technical", 2, 2, "Minor", "Monitor")
    assert risk.risk_level == "Low"

    # Phase 11: Critical Amendment + Acknowledgement Gate
    am_svc = AmendmentService()
    am = am_svc.record_amendment(
        db=db_session,
        tender_id=tender.id,
        amendment_number="CORR-E2E",
        title="Deadline Extended",
        diff_summary="Extended by 7 days",
        affected_clauses=[],
        deadline_changed=True,
    )
    assert am_svc.check_submission_gate(db_session, tender.id)["ready_for_submission"] is False
    am_svc.acknowledge_amendment(db_session, am.id, user_id="lead-1")
    assert am_svc.check_submission_gate(db_session, tender.id)["ready_for_submission"] is True

    # Phase 12: Notification
    notif = NotificationService.create_notification(
        db=db_session,
        organization_id=org.id,
        title="Ready for Human Approval",
        message="All gates cleared for E2E Cloud Tender.",
    )
    assert notif.is_read is False
    _ = ProposalRevisionService(db_session)
