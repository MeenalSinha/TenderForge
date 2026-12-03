"""
Tenant Isolation Security Tests — Phase 3 Enterprise Identity & Security.

Tests that verify cross-tenant access is properly denied at the data layer,
returning 404 (not 403) to avoid confirming resource existence to unauthorized callers.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import resolve_organization, resolve_workspace
from backend.app.infrastructure.database.models import (
    CompanyEvidence,
    Document,
    Organization,
    OrganizationMember,
    Tender,
    User,
    Workspace,
)
from backend.app.services.auth_service import AuthService
from fastapi import HTTPException


def test_cross_organization_document_access_denied(db_session: Session):
    """User A tries to access org B's document → 404."""
    # Create two organizations with workspaces
    org_a = Organization(id=str(uuid4()), name="Org A", slug="org-a")
    org_b = Organization(id=str(uuid4()), name="Org B", slug="org-b")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    ws_a = Workspace(
        id=str(uuid4()),
        organization_id=org_a.id,
        name="Workspace A",
    )
    ws_b = Workspace(
        id=str(uuid4()),
        organization_id=org_b.id,
        name="Workspace B",
    )
    db_session.add_all([ws_a, ws_b])
    db_session.flush()

    # Create two users
    user_a = User(
        id=str(uuid4()),
        email="user_a@orga.com",
        hashed_password="hash_a",
        full_name="User A",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email="user_b@orgb.com",
        hashed_password="hash_b",
        full_name="User B",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([user_a, user_b])
    db_session.flush()

    # Assign memberships
    member_a = OrganizationMember(
        organization_id=org_a.id, user_id=user_a.id, role="Author"
    )
    member_b = OrganizationMember(
        organization_id=org_b.id, user_id=user_b.id, role="Author"
    )
    db_session.add_all([member_a, member_b])
    db_session.flush()

    # Create a document in org B's workspace
    doc_b = Document(
        id=str(uuid4()),
        workspace_id=ws_b.id,
        original_filename="secret_doc.pdf",
        storage_path="/storage/secret.pdf",
        mime_type="application/pdf",
        file_extension=".pdf",
        file_size_bytes=1024,
        checksum_sha256="abc123",
        document_category="tender_notice",
        processing_status="parsed",
    )
    db_session.add(doc_b)
    db_session.commit()

    # User A principal tries to access org B
    principal_a = {"user_id": user_a.id, "email": user_a.email}

    # Attempt to resolve org B access as user A → should raise 404
    with pytest.raises(HTTPException) as exc_info:
        resolve_organization(db_session, principal_a, org_b.id)
    assert exc_info.value.status_code == 404
    assert "not found or access denied" in exc_info.value.detail.lower()


def test_cross_workspace_access_denied(db_session: Session):
    """User A tries to access workspace in org B → 404."""
    # Create two organizations with workspaces
    org_a = Organization(id=str(uuid4()), name="Org A", slug="org-a")
    org_b = Organization(id=str(uuid4()), name="Org B", slug="org-b")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    ws_a = Workspace(
        id=str(uuid4()),
        organization_id=org_a.id,
        name="Workspace A",
    )
    ws_b = Workspace(
        id=str(uuid4()),
        organization_id=org_b.id,
        name="Workspace B",
    )
    db_session.add_all([ws_a, ws_b])
    db_session.flush()

    # Create two users
    user_a = User(
        id=str(uuid4()),
        email="user_a@orga.com",
        hashed_password="hash_a",
        full_name="User A",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email="user_b@orgb.com",
        hashed_password="hash_b",
        full_name="User B",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([user_a, user_b])
    db_session.flush()

    # Assign memberships
    member_a = OrganizationMember(
        organization_id=org_a.id, user_id=user_a.id, role="Author"
    )
    member_b = OrganizationMember(
        organization_id=org_b.id, user_id=user_b.id, role="Author"
    )
    db_session.add_all([member_a, member_b])
    db_session.commit()

    # User A principal tries to access workspace B
    principal_a = {"user_id": user_a.id, "email": user_a.email}

    # Attempt to resolve workspace B access as user A → should raise 404
    with pytest.raises(HTTPException) as exc_info:
        resolve_workspace(db_session, principal_a, ws_b.id)
    assert exc_info.value.status_code == 404
    assert "not found or access denied" in exc_info.value.detail.lower()


def test_valid_organization_access_succeeds(db_session: Session):
    """User A accesses their own org → success."""
    # Create organization and workspace
    org_a = Organization(id=str(uuid4()), name="Org A", slug="org-a")
    db_session.add(org_a)
    db_session.flush()

    ws_a = Workspace(
        id=str(uuid4()),
        organization_id=org_a.id,
        name="Workspace A",
    )
    db_session.add(ws_a)
    db_session.flush()

    # Create user
    user_a = User(
        id=str(uuid4()),
        email="user_a@orga.com",
        hashed_password="hash_a",
        full_name="User A",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user_a)
    db_session.flush()

    # Assign membership
    member_a = OrganizationMember(
        organization_id=org_a.id, user_id=user_a.id, role="Author"
    )
    db_session.add(member_a)
    db_session.commit()

    # User A principal accesses their own org
    principal_a = {"user_id": user_a.id, "email": user_a.email}

    # Should succeed and return the org_id
    result = resolve_organization(db_session, principal_a, org_a.id)
    assert result == org_a.id


def test_valid_workspace_access_succeeds(db_session: Session):
    """User A accesses their own workspace → success."""
    # Create organization and workspace
    org_a = Organization(id=str(uuid4()), name="Org A", slug="org-a")
    db_session.add(org_a)
    db_session.flush()

    ws_a = Workspace(
        id=str(uuid4()),
        organization_id=org_a.id,
        name="Workspace A",
    )
    db_session.add(ws_a)
    db_session.flush()

    # Create user
    user_a = User(
        id=str(uuid4()),
        email="user_a@orga.com",
        hashed_password="hash_a",
        full_name="User A",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user_a)
    db_session.flush()

    # Assign membership
    member_a = OrganizationMember(
        organization_id=org_a.id, user_id=user_a.id, role="Author"
    )
    db_session.add(member_a)
    db_session.commit()

    # User A principal accesses their own workspace
    principal_a = {"user_id": user_a.id, "email": user_a.email}

    # Should succeed and return the workspace_id
    result = resolve_workspace(db_session, principal_a, ws_a.id)
    assert result == ws_a.id


def test_cross_tenant_evidence_access_denied(db_session: Session):
    """Verify that attempting to query evidence from another org returns 404 when resolved via tenant guard."""
    # Create two organizations
    org_a = Organization(id=str(uuid4()), name="Org A", slug="org-a")
    org_b = Organization(id=str(uuid4()), name="Org B", slug="org-b")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    # Create two users
    user_a = User(
        id=str(uuid4()),
        email="user_a@orga.com",
        hashed_password="hash_a",
        full_name="User A",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email="user_b@orgb.com",
        hashed_password="hash_b",
        full_name="User B",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([user_a, user_b])
    db_session.flush()

    # Assign memberships
    member_a = OrganizationMember(
        organization_id=org_a.id, user_id=user_a.id, role="Viewer"
    )
    member_b = OrganizationMember(
        organization_id=org_b.id, user_id=user_b.id, role="Viewer"
    )
    db_session.add_all([member_a, member_b])
    db_session.flush()

    # Create evidence for org B
    evidence_b = CompanyEvidence(
        id=str(uuid4()),
        organization_id=org_b.id,
        evidence_type="certification",
        title="ISO 9001:2015",
        summary="Quality Management Certification",
        status="active",
    )
    db_session.add(evidence_b)
    db_session.commit()

    # User A principal tries to resolve org B
    principal_a = {"user_id": user_a.id, "email": user_a.email}

    # Attempt to resolve org B access as user A → should raise 404
    with pytest.raises(HTTPException) as exc_info:
        resolve_organization(db_session, principal_a, org_b.id)
    assert exc_info.value.status_code == 404
    assert "not found or access denied" in exc_info.value.detail.lower()


def test_nonexistent_workspace_returns_404(db_session: Session):
    """Attempting to resolve a nonexistent workspace → 404."""
    # Create organization and user
    org_a = Organization(id=str(uuid4()), name="Org A", slug="org-a")
    db_session.add(org_a)
    db_session.flush()

    user_a = User(
        id=str(uuid4()),
        email="user_a@orga.com",
        hashed_password="hash_a",
        full_name="User A",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user_a)
    db_session.flush()

    member_a = OrganizationMember(
        organization_id=org_a.id, user_id=user_a.id, role="Author"
    )
    db_session.add(member_a)
    db_session.commit()

    principal_a = {"user_id": user_a.id, "email": user_a.email}
    fake_workspace_id = str(uuid4())

    # Attempt to resolve nonexistent workspace → 404
    with pytest.raises(HTTPException) as exc_info:
        resolve_workspace(db_session, principal_a, fake_workspace_id)
    assert exc_info.value.status_code == 404
    assert "workspace not found" in exc_info.value.detail.lower()


def test_cross_tenant_tender_isolation(db_session: Session):
    """User A cannot resolve access to a tender in org B's workspace."""
    # Create two organizations with workspaces
    org_a = Organization(id=str(uuid4()), name="Org A", slug="org-a")
    org_b = Organization(id=str(uuid4()), name="Org B", slug="org-b")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    ws_a = Workspace(
        id=str(uuid4()),
        organization_id=org_a.id,
        name="Workspace A",
    )
    ws_b = Workspace(
        id=str(uuid4()),
        organization_id=org_b.id,
        name="Workspace B",
    )
    db_session.add_all([ws_a, ws_b])
    db_session.flush()

    # Create two users
    user_a = User(
        id=str(uuid4()),
        email="user_a@orga.com",
        hashed_password="hash_a",
        full_name="User A",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    user_b = User(
        id=str(uuid4()),
        email="user_b@orgb.com",
        hashed_password="hash_b",
        full_name="User B",
        role="Author",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([user_a, user_b])
    db_session.flush()

    # Assign memberships
    member_a = OrganizationMember(
        organization_id=org_a.id, user_id=user_a.id, role="Author"
    )
    member_b = OrganizationMember(
        organization_id=org_b.id, user_id=user_b.id, role="Author"
    )
    db_session.add_all([member_a, member_b])
    db_session.flush()

    # Create a tender in org B's workspace
    tender_b = Tender(
        id=str(uuid4()),
        workspace_id=ws_b.id,
        reference_number="TENDER-B-001",
        title="Confidential Tender B",
        status="draft",
    )
    db_session.add(tender_b)
    db_session.commit()

    # User A principal tries to resolve workspace B (which contains tender_b)
    principal_a = {"user_id": user_a.id, "email": user_a.email}

    # Attempt to resolve workspace B access as user A → should raise 404
    with pytest.raises(HTTPException) as exc_info:
        resolve_workspace(db_session, principal_a, ws_b.id)
    assert exc_info.value.status_code == 404
    assert "not found or access denied" in exc_info.value.detail.lower()
