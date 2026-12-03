"""Independent Audit Regression Tests for Phases 4-12 (IDOR, Gates, Gateway, HTTP Routes)."""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security_auth import hash_password
from backend.app.infrastructure.database.models import (
    KnowledgeAsset,
    Notification,
    Organization,
    OrganizationMember,
    ProcurementSource,
    Proposal,
    SourceOpportunity,
    Tender,
    TenderAmendment,
    User,
    Workspace,
)

API_PREFIX = settings.API_V1_PREFIX


def _seed_orgs_and_users(db: Session):
    org_a = Organization(id=str(uuid4()), name="Audit Org A", slug=f"aud-a-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="Audit Org B", slug=f"aud-b-{uuid4().hex[:6]}")
    db.add_all([org_a, org_b])
    db.flush()

    ws_a = Workspace(id=str(uuid4()), organization_id=org_a.id, name="Audit WS A")
    ws_b = Workspace(id=str(uuid4()), organization_id=org_b.id, name="Audit WS B")
    db.add_all([ws_a, ws_b])
    db.flush()

    pw = hash_password("StrongAudit!2026")
    user_a = User(
        id=str(uuid4()),
        email=f"aud_a_{uuid4().hex[:6]}@alpha-audit.com",
        hashed_password=pw,
        full_name="Audit User A",
        role="Approver",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email=f"aud_b_{uuid4().hex[:6]}@beta-audit.com",
        hashed_password=pw,
        full_name="Audit User B",
        role="Approver",
        is_active=True,
        is_verified=True,
    )
    db.add_all([user_a, user_b])
    db.flush()

    db.add_all([
        OrganizationMember(organization_id=org_a.id, user_id=user_a.id, role="Approver", status="active"),
        OrganizationMember(organization_id=org_b.id, user_id=user_b.id, role="Approver", status="active"),
    ])

    tender_a = Tender(workspace_id=ws_a.id, title="Org A Tender", reference_number="AUD-A-1")
    tender_b = Tender(workspace_id=ws_b.id, title="Org B Tender", reference_number="AUD-B-1")
    db.add_all([tender_a, tender_b])
    db.flush()

    prop_a = Proposal(tender_id=tender_a.id, title="Org A Prop", status="approved")
    prop_b = Proposal(tender_id=tender_b.id, title="Org B Prop", status="approved")
    db.add_all([prop_a, prop_b])

    src_b = ProcurementSource(organization_id=org_b.id, name="Org B Source", connector_type="manual_import")
    db.add(src_b)
    db.flush()

    opp_b = SourceOpportunity(
        source_id=src_b.id,
        organization_id=org_b.id,
        title="Org B Opp",
        buyer_name="Buyer B",
        deduplication_hash=uuid4().hex,
    )
    asset_b = KnowledgeAsset(organization_id=org_b.id, title="Org B Secret Asset", content="Secret")
    notif_b = Notification(organization_id=org_b.id, title="Org B Notif", message="Secret")
    db.add_all([opp_b, asset_b, notif_b])
    db.commit()

    return {
        "org_a": org_a,
        "org_b": org_b,
        "ws_a": ws_a,
        "user_a": user_a,
        "tender_a": tender_a,
        "tender_b": tender_b,
        "prop_a": prop_a,
        "prop_b": prop_b,
        "src_b": src_b,
        "opp_b": opp_b,
        "asset_b": asset_b,
    }


def _login(client: TestClient, email: str) -> dict:
    resp = client.post(f"{API_PREFIX}/auth/login", json={"email": email, "password": "StrongAudit!2026"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}


def test_cross_tenant_idor_across_phases_5_to_12(client: TestClient, db_session: Session):
    data = _seed_orgs_and_users(db_session)
    headers_a = _login(client, data["user_a"].email)

    # Org A cannot access Org B sources, opportunities, amendments, market, knowledge, submissions, coverage
    assert client.get(f"{API_PREFIX}/sources?organization_id={data['org_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/sources/{data['src_b'].id}/health", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/sources/{data['src_b'].id}/runs", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/opportunities?organization_id={data['org_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/opportunities/{data['opp_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/amendments", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/submission-gate", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/market/awards?organization_id={data['org_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/knowledge/assets/{data['asset_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/submissions?organization_id={data['org_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/proposals/{data['prop_b'].id}/coverage", headers=headers_a).status_code == 404

    # Org A's own endpoints succeed
    assert client.get(f"{API_PREFIX}/proposals/{data['prop_a'].id}/coverage", headers=headers_a).status_code == 200
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_a'].id}/submission-gate", headers=headers_a).status_code == 200
    assert client.get(f"{API_PREFIX}/switch/ai-gateway/telemetry", headers=headers_a).status_code == 200


def test_critical_amendment_blocks_http_bid_submission(client: TestClient, db_session: Session):
    data = _seed_orgs_and_users(db_session)
    headers_a = _login(client, data["user_a"].email)

    am = TenderAmendment(
        tender_id=data["tender_a"].id,
        amendment_number="CORR-99",
        title="Critical Scope Change",
        materiality="critical",
        diff_summary="Changed mandatory eligibility",
        affected_clauses=[],
    )
    db_session.add(am)
    db_session.commit()

    blocked = client.post(
        f"{API_PREFIX}/tenders/{data['tender_a'].id}/submissions",
        json={"final_bid_amount": 500000.0, "currency": "USD"},
        headers=headers_a,
    )
    assert blocked.status_code == 409

    ack = client.post(
        f"{API_PREFIX}/amendments/{am.id}/acknowledge",
        json={"notes": "Reviewed and incorporated"},
        headers=headers_a,
    )
    assert ack.status_code == 200

    allowed = client.post(
        f"{API_PREFIX}/tenders/{data['tender_a'].id}/submissions",
        json={"final_bid_amount": 500000.0, "currency": "USD"},
        headers=headers_a,
    )
    assert allowed.status_code == 201
