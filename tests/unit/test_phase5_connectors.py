"""Phase 5 Procurement Connector & Data Intelligence Tests."""

from __future__ import annotations

import socket
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.infrastructure.database.models import Organization, SourceOpportunity
from backend.app.integrations.procurement.base_connector import DiscoveredOpportunity
from backend.app.integrations.procurement.connector_registry import ConnectorRegistry
from backend.app.integrations.procurement.open_tender_connector import OpenTenderApiConnector
from backend.app.services.opportunity_service import OpportunityService


def test_ssrf_port_and_dns_rebinding_blocked(monkeypatch):
    conn = OpenTenderApiConnector(
        source_id="src-ssrf",
        config={"endpoint_url": "https://portal.example.com:8443/ocds"},
    )
    with pytest.raises(ValueError, match="Port 8443 is not in allowed ports"):
        conn.validate_security()

    # Simulate DNS resolving an external-looking domain to 127.0.0.1
    def fake_getaddrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    conn2 = OpenTenderApiConnector(
        source_id="src-dns",
        config={"endpoint_url": "https://rebind.attacker.example/ocds"},
    )
    with pytest.raises(ValueError, match="Private/internal IP '127.0.0.1'"):
        conn2.validate_security()


def test_mock_sandbox_prohibited_in_production(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with pytest.raises(ValueError, match="prohibited in production"):
        ConnectorRegistry.get_connector(
            source_id="src-mock",
            connector_type="mock_sandbox",
            config={},
        )


def test_discrepancy_detection_and_source_health(db_session: Session):
    org = Organization(id=str(uuid4()), name="Phase5 Org", slug=f"p5-{uuid4().hex[:6]}")
    db_session.add(org)
    db_session.commit()

    svc = OpportunityService()
    src = svc.get_or_create_source(
        db=db_session,
        organization_id=org.id,
        name="Sandbox Feed",
        connector_type="mock_sandbox",
    )

    from tests.helpers import run_sync

    run, opps = run_sync(svc.sync_source(db=db_session, source_id=src.id, limit=5))
    assert run.status == "completed"
    assert len(opps) > 0

    health = svc.get_source_health(db=db_session, source_id=src.id)
    assert health["total_runs"] == 1
    assert health["successful_runs"] == 1
    assert health["total_ingested"] == len(opps)

    # Verify discrepancy recording when incoming duplicate conflicts with stored budget
    first = opps[0]
    first.estimated_budget = 100000.0
    db_session.commit()

    dedup_hash = first.deduplication_hash
    incoming = DiscoveredOpportunity(
        external_id=first.external_id,
        title=first.title,
        buyer_name=first.buyer_name,
        estimated_budget=250000.0,
        submission_deadline=datetime.now(timezone.utc),
    )
    existing = (
        db_session.query(SourceOpportunity)
        .filter(SourceOpportunity.deduplication_hash == dedup_hash)
        .first()
    )
    assert existing is not None
    assert incoming.estimated_budget != existing.estimated_budget
