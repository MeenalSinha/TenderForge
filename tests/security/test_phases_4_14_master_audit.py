"""Master Audit Regression Tests for Phases 4-14 (AUD-04-001, AUD-06-001, AUD-08-001, AUD-12-001)."""

from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security_auth import hash_password
from backend.app.infrastructure.database.models import (
    CompanyEvidence,
    Document,
    EvidenceRequirementLink,
    Organization,
    OrganizationMember,
    ProcurementSource,
    SourceOpportunity,
    Tender,
    TenderRequirement,
    User,
    Workspace,
)
from backend.app.services.opportunity_matching_service import OpportunityMatchingService

API_PREFIX = settings.API_V1_PREFIX


def _seed_master_audit_tenants(db: Session):
    org_a = Organization(id=str(uuid4()), name="Master Org A", slug=f"ma-a-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="Master Org B", slug=f"ma-b-{uuid4().hex[:6]}")
    db.add_all([org_a, org_b])
    db.flush()

    ws_a = Workspace(id=str(uuid4()), organization_id=org_a.id, name="Master WS A")
    ws_b = Workspace(id=str(uuid4()), organization_id=org_b.id, name="Master WS B")
    db.add_all([ws_a, ws_b])
    db.flush()

    pw = hash_password("StrongPass!2026")
    user_a = User(
        id=str(uuid4()),
        email=f"ma_a_{uuid4().hex[:6]}@alpha.com",
        hashed_password=pw,
        full_name="Reviewer A",
        role="Reviewer",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email=f"ma_b_{uuid4().hex[:6]}@beta.com",
        hashed_password=pw,
        full_name="Reviewer B",
        role="Reviewer",
        is_active=True,
        is_verified=True,
    )
    db.add_all([user_a, user_b])
    db.flush()
    db.add_all([
        OrganizationMember(organization_id=org_a.id, user_id=user_a.id, role="Reviewer", status="active"),
        OrganizationMember(organization_id=org_b.id, user_id=user_b.id, role="Reviewer", status="active"),
    ])

    tender_a = Tender(workspace_id=ws_a.id, title="Tender A", reference_number="MA-A")
    tender_b = Tender(workspace_id=ws_b.id, title="Tender B", reference_number="MA-B")
    db.add_all([tender_a, tender_b])
    db.flush()

    doc_b = Document(
        workspace_id=ws_b.id,
        original_filename="secret_b.pdf",
        file_extension=".pdf",
        mime_type="application/pdf",
        file_size_bytes=128,
        checksum_sha256="b" * 64,
        storage_path="local/secret_b.pdf",
        processing_status="parsed",
    )
    db.add(doc_b)

    req_a = TenderRequirement(
        tender_id=tender_a.id,
        category="technical",
        description="ISO 27001",
        source_excerpt="ISO 27001 certification required.",
    )
    ev_a = CompanyEvidence(organization_id=org_a.id, evidence_type="certification", title="ISO 27001")
    db.add_all([req_a, ev_a])
    db.flush()

    link_a = EvidenceRequirementLink(requirement_id=req_a.id, evidence_id=ev_a.id, match_status="Pending")
    db.add(link_a)

    src_b = ProcurementSource(organization_id=org_b.id, name="Src B", connector_type="mock_sandbox")
    db.add(src_b)
    db.flush()
    opp_b = SourceOpportunity(
        source_id=src_b.id,
        organization_id=org_b.id,
        external_id="OPP-B-1",
        title="Org B Opportunity",
        buyer_name="Buyer B",
        deduplication_hash="d" * 64,
    )
    db.add(opp_b)
    db.commit()
    return {
        "org_a": org_a,
        "org_b": org_b,
        "ws_a": ws_a,
        "ws_b": ws_b,
        "user_a": user_a,
        "user_b": user_b,
        "tender_a": tender_a,
        "tender_b": tender_b,
        "link_a": link_a,
        "opp_b": opp_b,
    }


def _login(client: TestClient, email: str) -> dict:
    r = client.post(f"{API_PREFIX}/auth/login", json={"email": email, "password": "StrongPass!2026"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['data']['access_token']}"}


def test_master_audit_idor_and_spoofing_regressions(client: TestClient, db_session: Session):
    data = _seed_master_audit_tenants(db_session)
    hdr_a = _login(client, data["user_a"].email)

    # AUD-04-001: Org A cannot list Org B's documents or omit workspace_id to see Org B's docs
    r_list_default = client.get(f"{API_PREFIX}/documents", headers=hdr_a)
    assert r_list_default.status_code == 200
    assert all(item["workspace_id"] == data["ws_a"].id for item in r_list_default.json()["data"]["items"])

    r_list_b = client.get(f"{API_PREFIX}/documents?workspace_id={data['ws_b'].id}", headers=hdr_a)
    assert r_list_b.status_code == 404

    # AUD-06-001: ProofLink confirmation uses authenticated principal.user_id, ignoring spoofed user_id
    r_confirm = client.post(
        f"{API_PREFIX}/prooflink/{data['link_a'].id}/confirm",
        json={"user_id": "spoofed-admin-id", "status": "Human Confirmed"},
        headers=hdr_a,
    )
    assert r_confirm.status_code == 200
    assert r_confirm.json()["data"]["verified_by_user_id"] == data["user_a"].id

    # AUD-08-001: Service-layer cross-org opportunity matching is rejected
    with pytest.raises(ValueError, match="does not belong"):
        OpportunityMatchingService().evaluate_opportunity(db_session, data["opp_b"].id, data["org_a"].id)

    # AUD-12-001: Org A cannot attach a HumanTask to Org B's tender_id
    r_task = client.post(
        f"{API_PREFIX}/tasks",
        json={"task_type": "approval", "title": "Injected task", "tender_id": data["tender_b"].id},
        headers=hdr_a,
    )
    assert r_task.status_code == 404
