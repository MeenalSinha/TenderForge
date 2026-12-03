"""Phase 17 Tests: Versioned Governance Policies, SoD, Hash-Chained Audit & Legal Holds."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.errors import SecurityError
from backend.app.core.security_auth import hash_password
from backend.app.infrastructure.database.models import (
    BidEvaluation,
    GovernanceAuditEvent,
    Organization,
    OrganizationMember,
    Proposal,
    ProposalQualityCheck,
    ProposalRevision,
    ProposalSection,
    Tender,
    User,
    Workspace,
)
from backend.app.services.approval_service import ApprovalService
from backend.app.services.export_service import ExportService
from backend.app.services.governance_service import GovernanceService

API_PREFIX = settings.API_V1_PREFIX


def test_phase17_governance_sod_hash_chain_and_legal_holds(client: TestClient, db_session: Session):
    org_a = Organization(id=str(uuid4()), name="P17 Org A", slug=f"p17-a-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="P17 Org B", slug=f"p17-b-{uuid4().hex[:6]}")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    pw = hash_password("StrongPass!2026")
    admin_a = User(
        id=str(uuid4()),
        email=f"p17a_{uuid4().hex[:6]}@alpha.com",
        hashed_password=pw,
        full_name="Gov Admin A",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    admin_b = User(
        id=str(uuid4()),
        email=f"p17b_{uuid4().hex[:6]}@beta.com",
        hashed_password=pw,
        full_name="Gov Admin B",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([admin_a, admin_b])
    db_session.flush()
    db_session.add_all([
        OrganizationMember(organization_id=org_a.id, user_id=admin_a.id, role="Admin", status="active"),
        OrganizationMember(organization_id=org_b.id, user_id=admin_b.id, role="Admin", status="active"),
    ])
    db_session.commit()

    hdr_a = {
        "Authorization": f"Bearer {client.post(f'{API_PREFIX}/auth/login', json={'email': admin_a.email, 'password': 'StrongPass!2026'}).json()['data']['access_token']}"
    }
    hdr_b = {
        "Authorization": f"Bearer {client.post(f'{API_PREFIX}/auth/login', json={'email': admin_b.email, 'password': 'StrongPass!2026'}).json()['data']['access_token']}"
    }

    # Versioned policy creation
    r1 = client.post(
        f"{API_PREFIX}/governance/policies",
        json={"policy_name": "bid_approval", "rules": {"min_approvers": 1}, "change_reason": "Initial policy"},
        headers=hdr_a,
    )
    assert r1.status_code == 201
    assert r1.json()["policy"]["version_number"] == 1

    r2 = client.post(
        f"{API_PREFIX}/governance/policies",
        json={"policy_name": "bid_approval", "rules": {"min_approvers": 2}, "change_reason": "Two-person rule"},
        headers=hdr_a,
    )
    assert r2.status_code == 201
    assert r2.json()["policy"]["version_number"] == 2

    # SoD self-approval blocked
    svc = GovernanceService()
    with pytest.raises(SecurityError, match="Segregation-of-duties"):
        svc.enforce_segregation_of_duties(admin_a.id, admin_a.id, "proposal_approval")

    # Legal hold blocks deletion assertion
    r_hold = client.post(
        f"{API_PREFIX}/governance/legal-holds",
        json={"resource_type": "tender", "resource_id": "t-999", "reason": "Audit investigation"},
        headers=hdr_a,
    )
    assert r_hold.status_code == 201
    with pytest.raises(SecurityError, match="legal hold"):
        svc.assert_not_under_legal_hold(db_session, org_a.id, "tender", "t-999")

    # Self-delegation rejected
    r_del = client.post(
        f"{API_PREFIX}/governance/delegations",
        json={
            "delegate_user_id": admin_a.id,
            "delegated_role": "Approver",
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        },
        headers=hdr_a,
    )
    assert r_del.status_code == 400

    # Hash-chained audit log verifies intact, then detects tampering
    r_aud = client.get(f"{API_PREFIX}/governance/audit-events", headers=hdr_a)
    assert r_aud.status_code == 200
    assert r_aud.json()["chain_verification"]["valid"] is True

    ev = db_session.query(GovernanceAuditEvent).filter(GovernanceAuditEvent.organization_id == org_a.id).first()
    ev.reason = "TAMPERED_SILENTLY"
    db_session.commit()
    tamper = svc.verify_audit_chain(db_session, org_a.id)
    assert tamper["valid"] is False

    # Cross-tenant isolation
    assert client.get(f"{API_PREFIX}/governance/policies?organization_id={org_a.id}", headers=hdr_b).status_code == 404
    assert client.get(f"{API_PREFIX}/governance/audit-events?organization_id={org_a.id}", headers=hdr_b).status_code == 404

    # Cross-service enforcement: SoD in ApprovalService & LegalHold in ExportService
    ws_a = Workspace(id=str(uuid4()), organization_id=org_a.id, name="P17 WS")
    db_session.add(ws_a)
    db_session.flush()
    tender_a = Tender(workspace_id=ws_a.id, title="Gov Tender", reference_number="GOV-1")
    db_session.add(tender_a)
    db_session.flush()
    db_session.add(
        BidEvaluation(
            tender_id=tender_a.id,
            dimensions={},
            overall_score=90.0,
            eligibility_gates_passed=True,
            failed_gates=[],
            recommendation="BID",
            conditions=[],
            executive_summary="OK",
        )
    )
    prop = Proposal(tender_id=tender_a.id, title="Gov Prop", status="pending_human_review", current_version=1)
    db_session.add(prop)
    db_session.flush()
    db_session.add(ProposalSection(proposal_id=prop.id, section_number="1", title="Sec", content="Body"))
    db_session.add(ProposalQualityCheck(proposal_id=prop.id, formatting_score=100.0, placeholder_count=0, passed=True))
    db_session.add(
        ProposalRevision(
            proposal_id=prop.id,
            version_number=1,
            author_type="human",
            author_id=admin_a.id,
            change_summary="Initial",
            snapshot={},
        )
    )
    db_session.commit()

    # Enable SoD policy -> author (admin_a) cannot self-approve
    svc.upsert_policy(db_session, org_a.id, "segregation_of_duties", {"prevent_self_approval": True}, admin_a.id, "Enable SoD")
    with pytest.raises(SecurityError, match="Segregation-of-duties"):
        ApprovalService().record_decision(
            db_session, tender_a.id, admin_a.id, "Gov Admin A", "Approver", "Approved", "Self approve attempt", proposal_id=prop.id
        )

    # Independent approver succeeds, package generated, legal hold blocks revocation
    ApprovalService().record_decision(
        db_session, tender_a.id, "independent-approver", "Independent", "Approver", "Approved", "Independent signoff", proposal_id=prop.id
    )
    pkg = ExportService().generate_validated_bid_package(db_session, tender_a.id, user_id="independent-approver")
    svc.place_legal_hold(db_session, org_a.id, "bid_package", pkg.id, "Litigation hold", admin_a.id)
    with pytest.raises(SecurityError, match="legal hold"):
        ExportService().revoke_package(db_session, pkg.id, "Attempted deletion under hold")
