"""Phase 13 Unit Tests: Bid Readiness Engine, Package Integrity, & Handover."""

from __future__ import annotations

import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.errors import SecurityError
from backend.app.infrastructure.database.models import (
    BidEvaluation,
    ClaimLineage,
    HumanApproval,
    Organization,
    Proposal,
    ProposalQualityCheck,
    ProposalRevision,
    ProposalSection,
    Tender,
    TenderAmendment,
    Workspace,
)
from backend.app.services.bid_readiness_service import BidReadinessService
from backend.app.services.export_service import ExportService


def _seed_ready_tender(db: Session):
    org = Organization(id=str(uuid4()), name="P13 Org", slug=f"p13-{uuid4().hex[:6]}")
    db.add(org)
    db.flush()
    ws = Workspace(id=str(uuid4()), organization_id=org.id, name="P13 WS")
    db.add(ws)
    db.flush()
    tender = Tender(workspace_id=ws.id, title="P13 Tender", reference_number="P13-001")
    db.add(tender)
    db.flush()
    db.add(
        BidEvaluation(
            tender_id=tender.id,
            dimensions={"eligibility": 100},
            overall_score=90.0,
            eligibility_gates_passed=True,
            failed_gates=[],
            recommendation="BID",
            conditions=[],
            executive_summary="Eligible",
        )
    )
    prop = Proposal(tender_id=tender.id, title="P13 Proposal", status="approved", current_version=1)
    db.add(prop)
    db.flush()
    db.add(ProposalSection(proposal_id=prop.id, section_number="1.0", title="Exec", content="Complete approved narrative."))
    db.add(ProposalQualityCheck(proposal_id=prop.id, formatting_score=100.0, placeholder_count=0, passed=True))
    db.add(
        HumanApproval(
            tender_id=tender.id,
            proposal_id=prop.id,
            decision="Approved",
            user_id="approver-1",
            user_name="Jane Approver",
            user_role="Approver",
            comments="Approved",
            signature_hash="c" * 64,
        )
    )
    db.commit()
    return org, ws, tender, prop


def test_readiness_blocked_by_critical_amendment_and_unblocked_after_ack(db_session: Session):
    _org, _ws, tender, _prop = _seed_ready_tender(db_session)
    am = TenderAmendment(
        tender_id=tender.id,
        amendment_number="CORR-13",
        title="Critical Update",
        materiality="critical",
        diff_summary="Deadline shifted",
        affected_clauses=[],
    )
    db_session.add(am)
    db_session.commit()

    readiness_svc = BidReadinessService()
    blocked = readiness_svc.assess_readiness(db_session, tender.id, assessed_by_user_id="u1")
    assert blocked.overall_status == "BLOCKED"
    assert len(blocked.blocking_reasons) >= 1

    with pytest.raises(SecurityError, match="blocked by readiness gate"):
        ExportService().generate_validated_bid_package(db_session, tender.id, user_id="u1")

    am.acknowledged_by_user_id = "reviewer-1"
    db_session.commit()

    ready = readiness_svc.assess_readiness(db_session, tender.id, assessed_by_user_id="u1")
    assert ready.overall_status in ("READY", "READY_WITH_WARNINGS")
    db_session.refresh(blocked)
    assert blocked.is_superseded is True


def test_package_generation_tamper_detection_and_handover(db_session: Session):
    _org, _ws, tender, _prop = _seed_ready_tender(db_session)
    export_svc = ExportService()
    pkg = export_svc.generate_validated_bid_package(db_session, tender.id, user_id="approver-1")
    assert pkg.status == "GENERATED"

    verified = export_svc.verify_package(db_session, pkg.id)
    assert verified["valid"] is True

    handover = export_svc.record_handover(
        db_session, pkg.id, user_id="approver-1", recipient_name="Bid Director", handover_channel="encrypted_portal_upload"
    )
    assert handover.recipient_name == "Bid Director"
    db_session.refresh(pkg)
    assert pkg.status == "HANDED_OVER"

    # Tamper with archive on disk -> verify_package must detect mismatch
    pkg_path = Path(settings.STORAGE_LOCAL_PATH) / pkg.storage_key
    with zipfile.ZipFile(str(pkg_path), "a") as zf:
        zf.writestr("tampered.txt", b"unauthorized modification")

    tamper_check = export_svc.verify_package(db_session, pkg.id)
    assert tamper_check["valid"] is False
    assert "mismatch" in tamper_check["reason"].lower()

    # Duplicate handover and revocation checks
    with pytest.raises(SecurityError, match="Cannot hand over"):
        export_svc.record_handover(db_session, pkg.id, user_id="approver-1", recipient_name="X", handover_channel="manual")

    revoked = export_svc.revoke_package(db_session, pkg.id, reason="Superseded by corrected BOQ")
    assert revoked.status == "REVOKED"
    with pytest.raises(SecurityError, match="already revoked"):
        export_svc.revoke_package(db_session, pkg.id, reason="Duplicate revoke")


def test_readiness_fail_closed_missing_eval_financial_dangling_evidence_and_stale_approval(db_session: Session):
    org, ws, tender, prop = _seed_ready_tender(db_session)
    # Remove evaluation -> must BLOCK (not fail-open)
    db_session.query(BidEvaluation).filter(BidEvaluation.tender_id == tender.id).delete()
    # Require financial proposal via estimated_value -> must BLOCK
    tender.estimated_value = 500000.0
    # Add dangling evidence reference -> must BLOCK
    db_session.add(
        ClaimLineage(
            tender_id=tender.id,
            proposal_id=prop.id,
            claim_text="ISO 27001 certified",
            evidence_extract="ISO 27001 certificate extract",
            evidence_id="non-existent-evidence-id",
            approval_status="approved",
            lineage_hash="a" * 64,
        )
    )
    # Add newer ProposalRevision after approval -> stale approval must BLOCK
    db_session.add(
        ProposalRevision(
            proposal_id=prop.id,
            version_number=2,
            author_type="author",
            author_id="u1",
            change_summary="Post-approval edit",
            snapshot={},
            created_at=datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=10),
        )
    )
    db_session.commit()

    assessment = BidReadinessService().assess_readiness(db_session, tender.id, assessed_by_user_id="u1")
    assert assessment.overall_status == "BLOCKED"
    domains = {f["domain"] for f in assessment.failed_checks}
    assert {"eligibility", "financial", "evidence", "approvals"}.issubset(domains)


def test_corrupted_zip_handled_safely_by_verify_package(db_session: Session):
    _org, _ws, tender, _prop = _seed_ready_tender(db_session)
    export_svc = ExportService()
    pkg = export_svc.generate_validated_bid_package(db_session, tender.id, user_id="approver-1")

    pkg_path = Path(settings.STORAGE_LOCAL_PATH) / pkg.storage_key
    pkg_path.write_bytes(b"not a valid zip file")
    # Update archive_sha256 to force verify_package into ZIP parsing branch
    pkg.archive_sha256 = export_svc._sha256_bytes(b"not a valid zip file")
    db_session.commit()

    res = export_svc.verify_package(db_session, pkg.id)
    assert res["valid"] is False
    assert "corrupted" in res["reason"].lower() or "malformed" in res["reason"].lower()
