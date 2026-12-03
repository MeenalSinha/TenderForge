"""Phase 10 Financial Decimal Invariants & Risk Governance Tests."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from backend.app.infrastructure.database.models import Organization, Tender, Workspace
from backend.app.services.financial_service import FinancialService
from backend.app.services.risk_service import RiskService


def _seed_tender(db: Session) -> Tender:
    org = Organization(id=str(uuid4()), name="Phase10 Org", slug=f"p10-{uuid4().hex[:6]}")
    db.add(org)
    db.flush()
    ws = Workspace(id=str(uuid4()), organization_id=org.id, name="Phase10 WS")
    db.add(ws)
    db.flush()
    tender = Tender(workspace_id=ws.id, title="Phase10 Tender", reference_number="P10-001")
    db.add(tender)
    db.commit()
    return tender


@pytest.mark.parametrize(
    "qty,rate,expected",
    [
        ("3", "100.33", "300.99"),
        ("7", "14.285", "100.03"),  # 14.285 rounds to 14.29 -> 7 * 14.29 = 100.03
        ("2.50", "40.00", "100.00"),
    ],
)
def test_financial_decimal_invariants_and_rejection(db_session: Session, qty: str, rate: str, expected: str):
    tender = _seed_tender(db_session)
    fin = FinancialService(db_session)
    fp = fin.create_financial_proposal(
        tender_id=tender.id,
        tax_rate_percent="10.00",
        contingency_rate_percent="0.00",
        overhead_rate_percent="0.00",
        margin_rate_percent="0.00",
    )

    item = fin.add_line_item(
        financial_proposal_id=fp.id,
        item_code="IT-01",
        description="Cloud Compute",
        category="Infrastructure",
        unit="month",
        quantity=qty,
        unit_rate=rate,
    )
    assert item.line_total == expected
    db_session.refresh(fp)
    assert Decimal(fp.subtotal) == Decimal(expected)

    with pytest.raises(ValueError, match="strictly positive"):
        fin.add_line_item(fp.id, "IT-02", "Zero", "Services", "hr", "0", "100.00")

    with pytest.raises(ValueError, match="cannot be negative"):
        fin.add_line_item(fp.id, "IT-03", "Neg", "Services", "hr", "1", "-50.00")


def test_ai_cannot_accept_high_severity_risk(db_session: Session):
    tender = _seed_tender(db_session)
    rsvc = RiskService(db_session)
    risk = rsvc.create_risk(
        tender_id=tender.id,
        title="Critical SLA Penalty",
        category="Legal",
        likelihood=5,
        impact=4,
        description="Unlimited liability clause.",
        mitigation_strategy="Negotiate cap.",
    )
    assert risk.risk_level == "High"

    with pytest.raises(ValueError, match="human review is required"):
        rsvc.update_risk_status(risk.id, status="Accepted", actor_type="agent")

    updated = rsvc.update_risk_status(risk.id, status="Mitigated", actor_type="human")
    assert updated.status == "Mitigated"
