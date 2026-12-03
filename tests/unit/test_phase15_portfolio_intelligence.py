"""Phase 15 Tests: Organization Portfolio Intelligence, Breakdowns, Forecasting & Strategic Planning."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security_auth import hash_password
from backend.app.infrastructure.database.models import (
    BidEvaluation,
    Organization,
    OrganizationMember,
    Tender,
    User,
    Workspace,
)
from backend.app.services.bid_outcome_service import BidOutcomeService

API_PREFIX = settings.API_V1_PREFIX


def test_phase15_portfolio_intelligence_strategic_plan_and_isolation(client: TestClient, db_session: Session):
    org_a = Organization(id=str(uuid4()), name="P15 Org A", slug=f"p15-a-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="P15 Org B", slug=f"p15-b-{uuid4().hex[:6]}")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    ws_a = Workspace(id=str(uuid4()), organization_id=org_a.id, name="P15 WS A")
    ws_b = Workspace(id=str(uuid4()), organization_id=org_b.id, name="P15 WS B")
    db_session.add_all([ws_a, ws_b])
    db_session.flush()

    pw = hash_password("StrongPass!2026")
    user_a = User(
        id=str(uuid4()),
        email=f"p15a_{uuid4().hex[:6]}@alpha.com",
        hashed_password=pw,
        full_name="User A",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email=f"p15b_{uuid4().hex[:6]}@beta.com",
        hashed_password=pw,
        full_name="User B",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([user_a, user_b])
    db_session.flush()
    db_session.add_all([
        OrganizationMember(organization_id=org_a.id, user_id=user_a.id, role="Viewer", status="active"),
        OrganizationMember(organization_id=org_b.id, user_id=user_b.id, role="Viewer", status="active"),
    ])

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    t_won = Tender(
        workspace_id=ws_a.id,
        title="Won Cloud Bid",
        issuing_authority="DoD",
        procurement_category="cloud",
        estimated_value=200000.0,
        currency="USD",
        status="won",
    )
    t_can = Tender(
        workspace_id=ws_a.id,
        title="Cancelled Bid",
        issuing_authority="DoD",
        procurement_category="cloud",
        estimated_value=150000.0,
        currency="USD",
        status="cancelled",
    )
    t_act1 = Tender(
        workspace_id=ws_a.id,
        title="Active Eligible Bid",
        issuing_authority="DoD",
        procurement_category="cloud",
        estimated_value=300000.0,
        currency="USD",
        submission_deadline=now + timedelta(hours=24),
        status="preparation",
    )
    t_act2 = Tender(
        workspace_id=ws_a.id,
        title="Active Failed-Gate High-Score Bid",
        issuing_authority="DoD",
        procurement_category="cloud",
        estimated_value=900000.0,
        currency="USD",
        submission_deadline=now + timedelta(hours=30),
        status="preparation",
    )
    db_session.add_all([t_won, t_can, t_act1, t_act2])
    db_session.flush()

    db_session.add_all([
        BidEvaluation(
            tender_id=t_act1.id,
            dimensions={},
            overall_score=75.0,
            eligibility_gates_passed=True,
            failed_gates=[],
            recommendation="BID",
            conditions=[],
            executive_summary="Eligible",
        ),
        BidEvaluation(
            tender_id=t_act2.id,
            dimensions={},
            overall_score=95.0,
            eligibility_gates_passed=False,
            failed_gates=["ISO 27001"],
            recommendation="NO-BID RECOMMENDED",
            conditions=[],
            executive_summary="Gate failed",
        ),
    ])
    db_session.commit()

    out_svc = BidOutcomeService()
    sub_w = out_svc.record_bid_submission(db_session, t_won.id, org_a.id, 200000.0, "USD")
    out_w = out_svc.record_bid_outcome(
        db_session, sub_w.id, outcome="won", outcome_source="official_award_notice", source_reference="AWD-15"
    )
    out_svc.verify_outcome(db_session, out_w.id, verified_by_user_id="rev-1")

    sub_c = out_svc.record_bid_submission(db_session, t_can.id, org_a.id, 150000.0, "USD")
    out_svc.record_bid_outcome(db_session, sub_c.id, outcome="cancelled")

    login_a = client.post(f"{API_PREFIX}/auth/login", json={"email": user_a.email, "password": "StrongPass!2026"})
    hdr_a = {"Authorization": f"Bearer {login_a.json()['data']['access_token']}"}
    login_b = client.post(f"{API_PREFIX}/auth/login", json={"email": user_b.email, "password": "StrongPass!2026"})
    hdr_b = {"Authorization": f"Bearer {login_b.json()['data']['access_token']}"}

    r_intel = client.get(f"{API_PREFIX}/portfolio/organization/intelligence", headers=hdr_a)
    assert r_intel.status_code == 200
    body = r_intel.json()
    assert body["outcomes"]["won"] == 1
    assert body["outcomes"]["cancelled"] == 1
    assert body["outcomes"]["eligible_decided"] == 1
    assert body["outcomes"]["win_rate_percentage"] == 100.0
    assert body["verified_awarded_value_by_currency"]["USD"] == "200000.00"
    assert body["forecasting"]["meets_statistical_threshold"] is False

    r_plan = client.get(f"{API_PREFIX}/portfolio/organization/strategic-plan", headers=hdr_a)
    assert r_plan.status_code == 200
    plan = r_plan.json()
    assert len(plan["deadline_conflicts"]) >= 1
    assert len(plan["concentration_warnings"]) >= 1
    # Eligible bid must outrank failed-gate high-score bid
    assert plan["prioritized_bids"][0]["tender_id"] == t_act1.id
    assert plan["prioritized_bids"][0]["eligibility_gates_passed"] is True

    # Cross-tenant isolation
    assert client.get(f"{API_PREFIX}/portfolio/organization/intelligence?organization_id={org_a.id}", headers=hdr_b).status_code == 404
    assert client.get(f"{API_PREFIX}/portfolio/organization/strategic-plan?organization_id={org_a.id}", headers=hdr_b).status_code == 404
