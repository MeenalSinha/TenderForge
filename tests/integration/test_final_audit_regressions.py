"""Final Master Audit Regression Tests (Backup/Restore, Delegation, LegalHold, Webhook Secret)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.errors import SecurityError
from backend.app.core.rbac import authenticate_user
from backend.app.core.security_auth import create_access_token, hash_token
from backend.app.infrastructure.database.models import (
    CompanyEvidence,
    Document,
    Organization,
    OrganizationMember,
    Proposal,
    Tender,
    User,
    UserSession,
    Workspace,
)
from backend.app.services.enterprise_integration_service import EnterpriseIntegrationService
from backend.app.services.evidence_service import EvidenceService
from backend.app.services.governance_service import GovernanceService
from backend.app.services.operations_service import OperationsService


def test_real_relational_and_storage_backup_restore_and_uniqueness(db_session: Session, tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_LOCAL_PATH", str(tmp_path))

    org = Organization(name="Backup Org", slug="backup-org-final")
    db_session.add(org)
    db_session.flush()

    ws = Workspace(organization_id=org.id, name="Backup WS")
    db_session.add(ws)
    db_session.flush()

    doc_file = tmp_path / "rfp_final.txt"
    doc_bytes = b"Confidential Tender RFP Specification 2026"
    doc_file.write_bytes(doc_bytes)
    import hashlib

    doc_sha = hashlib.sha256(doc_bytes).hexdigest()
    doc = Document(
        workspace_id=ws.id,
        original_filename="rfp_final.txt",
        storage_path=str(doc_file),
        mime_type="text/plain",
        file_extension=".txt",
        file_size_bytes=len(doc_bytes),
        checksum_sha256=doc_sha,
        processing_status="parsed",
    )
    db_session.add(doc)

    tender = Tender(workspace_id=ws.id, title="Cloud Migration RFP", currency="USD", estimated_value=250000.0)
    db_session.add(tender)
    db_session.flush()

    prop = Proposal(tender_id=tender.id, title="Cloud Proposal", current_version=1, status="drafting")
    db_session.add(prop)
    db_session.commit()

    svc = OperationsService()
    rec1 = svc.create_and_verify_backup(db_session, org.id)
    rec2 = svc.create_and_verify_backup(db_session, org.id)

    assert rec1.restore_verified is True
    assert rec2.restore_verified is True
    assert rec1.archive_path != rec2.archive_path
    assert "relational business record(s) across 12 tables" in rec1.restore_notes
    assert "1 document file(s)" in rec1.restore_notes


def test_role_delegation_validation_and_permission_resolution(db_session: Session):
    org = Organization(name="Deleg Org", slug="deleg-org-final")
    db_session.add(org)
    db_session.flush()

    ws = Workspace(organization_id=org.id, name="Deleg WS")
    db_session.add(ws)
    db_session.flush()

    approver = User(email="app@deleg.test", full_name="App", hashed_password="x", is_active=True)
    reviewer = User(email="rev@deleg.test", full_name="Rev", hashed_password="x", is_active=True)
    db_session.add_all([approver, reviewer])
    db_session.flush()

    db_session.add(OrganizationMember(organization_id=org.id, user_id=approver.id, role="Approver", status="active"))
    db_session.add(OrganizationMember(organization_id=org.id, user_id=reviewer.id, role="Reviewer", status="active"))

    token = create_access_token({"sub": reviewer.id, "email": reviewer.email, "role": "Reviewer", "org_id": org.id})
    sess = UserSession(
        user_id=reviewer.id,
        token_hash=hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
        is_revoked=False,
    )
    db_session.add(sess)
    db_session.commit()

    gov = GovernanceService()
    with pytest.raises(ValueError, match="Invalid delegated_role"):
        gov.create_delegation(
            db_session, org.id, approver.id, reviewer.id, "SuperAdmin", "organization",
            datetime.now(timezone.utc) + timedelta(days=1),
        )

    # Before delegation -> Reviewer
    principal_before = authenticate_user(authorization=f"Bearer {token}", db=db_session)
    assert principal_before.role == "Reviewer"

    # Active delegation -> elevated to Approver
    deleg = gov.create_delegation(
        db_session, org.id, approver.id, reviewer.id, "Approver", "organization",
        datetime.now(timezone.utc) + timedelta(days=1),
    )
    principal_after = authenticate_user(authorization=f"Bearer {token}", db=db_session)
    assert principal_after.role == "Approver"

    # Revoked delegation -> reverts to Reviewer
    deleg.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db_session.commit()
    principal_revoked = authenticate_user(authorization=f"Bearer {token}", db=db_session)
    assert principal_revoked.role == "Reviewer"


def test_legal_hold_blocks_evidence_revocation_and_webhook_secret_mismatch(db_session: Session):
    org = Organization(name="Hold Org", slug="hold-org-final")
    db_session.add(org)
    db_session.flush()

    ev = CompanyEvidence(organization_id=org.id, title="ISO 27001 Cert", evidence_type="certification", status="verified")
    db_session.add(ev)
    db_session.commit()

    gov = GovernanceService()
    gov.place_legal_hold(db_session, org.id, "company_evidence", ev.id, "Litigation freeze", "admin-1")

    with pytest.raises(SecurityError, match="active legal hold"):
        EvidenceService().revoke_evidence(db_session, ev.id, "Expired")

    integ = EnterpriseIntegrationService()
    sub, _secret = integ.create_webhook_subscription(db_session, org.id, "https://example.com/hook", ["bid.approved"])
    with pytest.raises(SecurityError, match="does not match subscription secret"):
        integ.enqueue_webhook_delivery(
            db_session, sub.id, org.id, "bid.approved", {"ok": True}, "idem-bad-sec", "wrong-secret"
        )
