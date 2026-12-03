"""Cross-Phase Scenarios A-E: Phase 13 & 14 HTTP API, E2E Finalization, & Tenant Isolation Tests."""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security_auth import hash_password
from backend.app.infrastructure.database.models import (
    BidEvaluation,
    HumanApproval,
    Organization,
    OrganizationMember,
    Proposal,
    ProposalQualityCheck,
    ProposalSection,
    Tender,
    TenderAmendment,
    User,
    Workspace,
)

API_PREFIX = settings.API_V1_PREFIX


def _seed_two_orgs(db: Session):
    org_a = Organization(id=str(uuid4()), name="P1314 Org A", slug=f"p1314-a-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="P1314 Org B", slug=f"p1314-b-{uuid4().hex[:6]}")
    db.add_all([org_a, org_b])
    db.flush()

    ws_a = Workspace(id=str(uuid4()), organization_id=org_a.id, name="WS A")
    ws_b = Workspace(id=str(uuid4()), organization_id=org_b.id, name="WS B")
    db.add_all([ws_a, ws_b])
    db.flush()

    pw = hash_password("StrongPass!2026")
    user_a = User(
        id=str(uuid4()),
        email=f"p13a_{uuid4().hex[:6]}@alpha-corp.com",
        hashed_password=pw,
        full_name="Approver A",
        role="Approver",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email=f"p13b_{uuid4().hex[:6]}@beta-corp.com",
        hashed_password=pw,
        full_name="Approver B",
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

    tender_a = Tender(workspace_id=ws_a.id, title="Tender A", reference_number="T-A-1")
    tender_b = Tender(workspace_id=ws_b.id, title="Tender B", reference_number="T-B-1")
    db.add_all([tender_a, tender_b])
    db.flush()

    prop_a = Proposal(tender_id=tender_a.id, title="Prop A", status="approved", current_version=1)
    prop_b = Proposal(tender_id=tender_b.id, title="Prop B", status="approved", current_version=1)
    db.add_all([prop_a, prop_b])
    db.flush()

    db.add_all([
        BidEvaluation(
            tender_id=tender_a.id,
            dimensions={"eligibility": 100},
            overall_score=92.0,
            eligibility_gates_passed=True,
            failed_gates=[],
            recommendation="BID",
            conditions=[],
            executive_summary="Eligible",
        ),
        ProposalSection(proposal_id=prop_a.id, section_number="1.0", title="Exec", content="Approved narrative"),
        ProposalQualityCheck(proposal_id=prop_a.id, formatting_score=100.0, placeholder_count=0, passed=True),
        HumanApproval(
            tender_id=tender_a.id,
            proposal_id=prop_a.id,
            decision="Approved",
            user_id=user_a.id,
            user_name="Approver A",
            user_role="Approver",
            comments="OK",
            signature_hash="d" * 64,
        ),
    ])
    db.commit()
    return {"org_a": org_a, "org_b": org_b, "user_a": user_a, "user_b": user_b, "tender_a": tender_a, "tender_b": tender_b}


def _login(client: TestClient, email: str) -> dict:
    r = client.post(f"{API_PREFIX}/auth/login", json={"email": email, "password": "StrongPass!2026"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['data']['access_token']}"}


def test_scenarios_a_to_e_finalization_outcomes_and_tenant_isolation(client: TestClient, db_session: Session):
    data = _seed_two_orgs(db_session)
    hdr_a = _login(client, data["user_a"].email)
    hdr_b = _login(client, data["user_b"].email)

    # Scenario B: Unacknowledged critical amendment blocks readiness & package generation
    am = TenderAmendment(
        tender_id=data["tender_a"].id,
        amendment_number="CORR-B",
        title="Critical Gate",
        materiality="critical",
        diff_summary="Gate added",
        affected_clauses=[],
    )
    db_session.add(am)
    db_session.commit()

    r_blocked = client.post(f"{API_PREFIX}/tenders/{data['tender_a'].id}/readiness-assessments", headers=hdr_a)
    assert r_blocked.status_code == 201
    assert r_blocked.json()["assessment"]["overall_status"] == "BLOCKED"

    pkg_blocked = client.post(f"{API_PREFIX}/tenders/{data['tender_a'].id}/bid-packages", headers=hdr_a)
    assert pkg_blocked.status_code == 409

    # Acknowledge critical amendment -> Scenario A: Ready -> Generate -> Verify -> Download -> Handover
    assert client.post(f"{API_PREFIX}/amendments/{am.id}/acknowledge", json={"notes": "Ack"}, headers=hdr_a).status_code == 200

    pkg_ok = client.post(f"{API_PREFIX}/tenders/{data['tender_a'].id}/bid-packages", headers=hdr_a)
    assert pkg_ok.status_code == 201
    pkg_id = pkg_ok.json()["package"]["id"]
    assert "storage_key" not in pkg_ok.json()["package"]

    ver = client.post(f"{API_PREFIX}/bid-packages/{pkg_id}/verify", headers=hdr_a)
    assert ver.status_code == 200
    assert ver.json()["verification"]["valid"] is True

    dl = client.get(f"{API_PREFIX}/bid-packages/{pkg_id}/download", headers=hdr_a)
    assert dl.status_code == 200

    ho = client.post(
        f"{API_PREFIX}/bid-packages/{pkg_id}/handover",
        json={"recipient_name": "Bid Director", "handover_channel": "manual_portal"},
        headers=hdr_a,
    )
    assert ho.status_code == 200
    assert "manual human action" in ho.json()["message"].lower()

    # Scenario E: Org B cannot view, verify, download, or hand over Org A's package
    assert client.get(f"{API_PREFIX}/bid-packages/{pkg_id}", headers=hdr_b).status_code == 404
    assert client.get(f"{API_PREFIX}/bid-packages/{pkg_id}/download", headers=hdr_b).status_code == 404
    assert client.post(f"{API_PREFIX}/bid-packages/{pkg_id}/verify", headers=hdr_b).status_code == 404

    # Scenario C & D: Record human-attested submission -> outcome -> correction -> debrief -> verify -> learning
    sub_resp = client.post(
        f"{API_PREFIX}/tenders/{data['tender_a'].id}/submissions",
        json={"final_bid_amount": 350000.0, "currency": "USD"},
        headers=hdr_a,
    )
    assert sub_resp.status_code == 201
    sub_id = sub_resp.json()["submission"]["id"]

    out1 = client.post(
        f"{API_PREFIX}/submissions/{sub_id}/outcome",
        json={"outcome": "lost", "primary_loss_reason": "pricing_uncompetitive"},
        headers=hdr_a,
    )
    assert out1.status_code == 200
    out_id = out1.json()["outcome"]["id"]

    out2 = client.post(
        f"{API_PREFIX}/submissions/{sub_id}/outcome",
        json={
            "outcome": "won",
            "winning_bidder": "P1314 Org A",
            "winning_amount": 350000.0,
            "outcome_source": "human_entered",
        },
        headers=hdr_a,
    )
    assert out2.status_code == 200

    # Scenario G: Human-entered outcome without official source/evidence cannot be officially verified
    bad_ver = client.post(f"{API_PREFIX}/outcomes/{out_id}/verify", json={"source_reference": "AWARD-01"}, headers=hdr_a)
    assert bad_ver.status_code == 400

    # Update with official_award_notice source -> verify succeeds
    out3 = client.post(
        f"{API_PREFIX}/submissions/{sub_id}/outcome",
        json={
            "outcome": "won",
            "winning_bidder": "P1314 Org A",
            "winning_amount": 350000.0,
            "outcome_source": "official_award_notice",
            "source_reference": "AWARD-01",
        },
        headers=hdr_a,
    )
    assert out3.status_code == 200

    hist = client.get(f"{API_PREFIX}/outcomes/{out_id}/history", headers=hdr_a)
    assert hist.status_code == 200
    assert len(hist.json()["revisions"]) == 2

    assert client.post(f"{API_PREFIX}/outcomes/{out_id}/verify", json={"source_reference": "AWARD-01"}, headers=hdr_a).status_code == 200
    assert client.post(
        f"{API_PREFIX}/outcomes/{out_id}/debrief",
        json={"commercial_notes": "Strong pricing", "technical_notes": "High score"},
        headers=hdr_a,
    ).status_code == 200

    # Org B cannot access Org A's outcome, history, handovers, or recommendations
    assert client.get(f"{API_PREFIX}/outcomes/{out_id}/history", headers=hdr_b).status_code == 404
    assert client.get(f"{API_PREFIX}/bid-packages/{pkg_id}/handovers", headers=hdr_b).status_code == 404
    assert client.get(f"{API_PREFIX}/analytics/learning-recommendations?organization_id={data['org_a'].id}", headers=hdr_b).status_code == 404

    # Generate learning recommendations via API and verify endpoint works cleanly
    gen_resp = client.post(f"{API_PREFIX}/analytics/learning-recommendations/generate", headers=hdr_a)
    assert gen_resp.status_code == 201
    assert client.get(f"{API_PREFIX}/analytics/learning-recommendations", headers=hdr_a).status_code == 200
