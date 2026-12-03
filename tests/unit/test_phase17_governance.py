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
    GovernanceAuditEvent,
    Organization,
    OrganizationMember,
    User,
)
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
