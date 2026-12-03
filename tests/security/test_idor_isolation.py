"""
Resource-Level IDOR (Insecure Direct Object Reference) Security Tests.

Authenticates as User A (Org A) over HTTP with a real JWT Bearer token and
verifies that accessing Org B's resources across documents, proposals,
evidence, and tenders returns HTTP 404 (not 200 or 403), while Org A's own
resources return HTTP 200.
"""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security_auth import hash_password
from backend.app.infrastructure.database.models import (
    CompanyEvidence,
    Document,
    Organization,
    OrganizationMember,
    Proposal,
    Tender,
    User,
    Workspace,
)

API_PREFIX = settings.API_V1_PREFIX


def _seed_two_orgs(db: Session):
    """Create Org A (with User A) and Org B (with User B), each with one resource of every type."""
    org_a = Organization(id=str(uuid4()), name="Org Alpha", slug=f"org-alpha-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="Org Beta", slug=f"org-beta-{uuid4().hex[:6]}")
    db.add_all([org_a, org_b])
    db.flush()

    ws_a = Workspace(id=str(uuid4()), organization_id=org_a.id, name="Workspace Alpha")
    ws_b = Workspace(id=str(uuid4()), organization_id=org_b.id, name="Workspace Beta")
    db.add_all([ws_a, ws_b])
    db.flush()

    pw_hash = hash_password("StrongPass!2026")
    user_a = User(
        id=str(uuid4()),
        email=f"user_a_{uuid4().hex[:6]}@alpha-corp.com",
        hashed_password=pw_hash,
        full_name="User Alpha",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email=f"user_b_{uuid4().hex[:6]}@beta-corp.com",
        hashed_password=pw_hash,
        full_name="User Beta",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db.add_all([user_a, user_b])
    db.flush()

    db.add_all([
        OrganizationMember(organization_id=org_a.id, user_id=user_a.id, role="Author", status="active"),
        OrganizationMember(organization_id=org_b.id, user_id=user_b.id, role="Author", status="active"),
    ])
    db.flush()

    doc_a = Document(
        id=str(uuid4()),
        workspace_id=ws_a.id,
        original_filename="alpha_rfp.pdf",
        storage_path="/storage/alpha_rfp.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=512,
        checksum_sha256="a" * 64,
        document_category="tender_notice",
        processing_status="parsed",
    )
    doc_b = Document(
        id=str(uuid4()),
        workspace_id=ws_b.id,
        original_filename="beta_secret.pdf",
        storage_path="/storage/beta_secret.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=512,
        checksum_sha256="b" * 64,
        document_category="tender_notice",
        processing_status="parsed",
    )
    db.add_all([doc_a, doc_b])
    db.flush()

    tender_a = Tender(
        id=str(uuid4()),
        workspace_id=ws_a.id,
        title="Alpha Tender",
        reference_number="ALP-001",
    )
    tender_b = Tender(
        id=str(uuid4()),
        workspace_id=ws_b.id,
        title="Beta Confidential Tender",
        reference_number="BET-001",
    )
    db.add_all([tender_a, tender_b])
    db.flush()

    proposal_a = Proposal(
        id=str(uuid4()),
        tender_id=tender_a.id,
        title="Alpha Proposal",
    )
    proposal_b = Proposal(
        id=str(uuid4()),
        tender_id=tender_b.id,
        title="Beta Confidential Proposal",
    )
    db.add_all([proposal_a, proposal_b])
    db.flush()

    evidence_a = CompanyEvidence(
        id=str(uuid4()),
        organization_id=org_a.id,
        evidence_type="certification",
        title="Alpha ISO 9001",
    )
    evidence_b = CompanyEvidence(
        id=str(uuid4()),
        organization_id=org_b.id,
        evidence_type="financial_audit",
        title="Beta Confidential Audit",
    )
    db.add_all([evidence_a, evidence_b])
    db.commit()

    return {
        "org_a": org_a,
        "org_b": org_b,
        "user_a": user_a,
        "doc_a": doc_a,
        "doc_b": doc_b,
        "tender_a": tender_a,
        "tender_b": tender_b,
        "proposal_a": proposal_a,
        "proposal_b": proposal_b,
        "evidence_a": evidence_a,
        "evidence_b": evidence_b,
    }


def _login_headers(client: TestClient, email: str) -> dict:
    resp = client.post(
        f"{API_PREFIX}/auth/login",
        json={"email": email, "password": "StrongPass!2026"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_idor_cross_org_resources_return_404(client: TestClient, db_session: Session):
    """User A (Org A) receives 404 for Org B documents, proposals, evidence, and tenders."""
    data = _seed_two_orgs(db_session)
    headers_a = _login_headers(client, data["user_a"].email)

    # Sanity check: User A CAN access Org A's own resources (HTTP 200)
    assert client.get(f"{API_PREFIX}/documents/{data['doc_a'].id}", headers=headers_a).status_code == 200
    assert client.get(f"{API_PREFIX}/proposals/{data['proposal_a'].id}", headers=headers_a).status_code == 200
    assert client.get(f"{API_PREFIX}/evidence/{data['evidence_a'].id}", headers=headers_a).status_code == 200
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_a'].id}", headers=headers_a).status_code == 200

    # IDOR checks: User A MUST receive HTTP 404 for Org B's resources
    assert client.get(f"{API_PREFIX}/documents/{data['doc_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/documents/{data['doc_b'].id}/content", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/documents/{data['doc_b'].id}/status", headers=headers_a).status_code == 404

    assert client.get(f"{API_PREFIX}/proposals/{data['proposal_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/proposals/{data['proposal_b'].id}/audit", headers=headers_a).status_code == 404

    assert client.get(f"{API_PREFIX}/evidence/{data['evidence_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/organizations/{data['org_b'].id}/evidence", headers=headers_a).status_code == 404

    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/requirements", headers=headers_a).status_code == 404

    # Extended IDOR checks across financial, risks, deadlines, compliance, bid-eval, prooflink, workflow, analytics, portfolio
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/financial-proposal", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/risks", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/deadlines", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/compliance", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/bid-evaluation", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/prooflink", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/workflow", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/tenders/{data['tender_b'].id}/criteria", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/proposals/{data['proposal_b'].id}/optimizations", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/workspaces/{data['tender_b'].workspace_id}/analytics", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/workspaces/{data['tender_b'].workspace_id}/portfolio", headers=headers_a).status_code == 404
    assert client.get(f"{API_PREFIX}/switch/rooms/{data['tender_b'].id}/history", headers=headers_a).status_code == 404


def test_ensure_default_workspace_blocked_in_production(db_session: Session, monkeypatch):
    """TD-22: Automatic default-workspace creation must fail in production."""
    import pytest

    from backend.app.core.config import settings
    from backend.app.services.document_service import ensure_default_workspace

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with pytest.raises(ValueError, match="disabled in production"):
        ensure_default_workspace(db_session, workspace_id="nonexistent-prod-ws")
