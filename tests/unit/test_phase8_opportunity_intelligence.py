"""Phase 8 Opportunity Intelligence & Non-Compensable Gate Invariant Tests."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import (
    Organization,
    OrganizationProfile,
    ProcurementSource,
    SourceOpportunity,
)
from backend.app.services.opportunity_matching_service import OpportunityMatchingService


def test_opportunity_comparison_and_gate_invariant(db_session: Session):
    org = Organization(id=str(uuid4()), name="Phase8 Org", slug=f"p8-{uuid4().hex[:6]}")
    db_session.add(org)
    db_session.flush()
    profile = OrganizationProfile(
        organization_id=org.id,
        legal_name="Phase8 Org LLC",
        registration_number="REG-P8-001",
        tax_id="TAX-P8-001",
        financial_metrics={"annual_turnover": 5000000.0},
        core_capabilities=["cloud", "cybersecurity"],
        certifications=["iso_27001"],
    )
    db_session.add(profile)
    src = ProcurementSource(
        organization_id=org.id,
        name="P8 Source",
        connector_type="manual_import",
        is_active=True,
    )
    db_session.add(src)
    db_session.flush()

    opp_eligible = SourceOpportunity(
        source_id=src.id,
        organization_id=org.id,
        title="Cloud Modernization",
        buyer_name="Gov Agency",
        procurement_category="cloud",
        estimated_budget=1000000.0,
        raw_payload={"mandatory_gates": ["iso_27001"]},
        deduplication_hash=uuid4().hex,
    )
    opp_ineligible = SourceOpportunity(
        source_id=src.id,
        organization_id=org.id,
        title="Defense Classified Cloud",
        buyer_name="Defense Dept",
        procurement_category="cloud",
        estimated_budget=1000000.0,
        raw_payload={"mandatory_gates": ["top_secret_clearance"]},
        deduplication_hash=uuid4().hex,
    )
    db_session.add_all([opp_eligible, opp_ineligible])
    db_session.commit()

    svc = OpportunityMatchingService()
    cmp = svc.compare_opportunities(db_session, org.id, [opp_ineligible.id, opp_eligible.id])
    assert cmp["count"] == 2
    assert cmp["comparisons"][0]["opportunity_id"] == opp_eligible.id
    assert cmp["comparisons"][0]["mandatory_gates_passed"] is True
    assert cmp["comparisons"][1]["mandatory_gates_passed"] is False
    assert cmp["comparisons"][1]["recommendation"] == "PURSUIT NOT RECOMMENDED"
