"""Phase 18 & 19 Tests: Tenant-Scoped Cache, Backup/Restore Verification, Ops Diagnostics & Release Preflight."""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.security_auth import hash_password
from backend.app.infrastructure.database.models import (
    Document,
    Organization,
    OrganizationMember,
    ProcessingJob,
    Tender,
    User,
    Workspace,
)
from backend.app.services.operations_service import OperationsService, TenantTTLCache

API_PREFIX = settings.API_V1_PREFIX


def test_phase18_19_cache_backup_restore_ops_and_preflight(client: TestClient, db_session: Session):
    # 1. TenantTTLCache isolation & explicit invalidation
    cache = TenantTTLCache(ttl_seconds=30.0)
    cache.set("org-1", "portfolio", "summary", {"total": 5})
    cache.set("org-2", "portfolio", "summary", {"total": 99})
    assert cache.get("org-1", "portfolio", "summary") == {"total": 5}
    assert cache.get("org-2", "portfolio", "summary") == {"total": 99}
    cache.invalidate_org("org-1")
    assert cache.get("org-1", "portfolio", "summary") is None
    assert cache.get("org-2", "portfolio", "summary") == {"total": 99}

    # 2. Seed Admin & Viewer in Org A, Admin in Org B
    org_a = Organization(id=str(uuid4()), name="P18 Org A", slug=f"p18-a-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="P18 Org B", slug=f"p18-b-{uuid4().hex[:6]}")
    db_session.add_all([org_a, org_b])
    db_session.flush()

    pw = hash_password("StrongPass!2026")
    admin_a = User(
        id=str(uuid4()),
        email=f"p18a_{uuid4().hex[:6]}@alpha.com",
        hashed_password=pw,
        full_name="Ops Admin A",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    viewer_a = User(
        id=str(uuid4()),
        email=f"p18v_{uuid4().hex[:6]}@alpha.com",
        hashed_password=pw,
        full_name="Ops Viewer A",
        role="Viewer",
        is_active=True,
        is_verified=True,
    )
    admin_b = User(
        id=str(uuid4()),
        email=f"p18b_{uuid4().hex[:6]}@beta.com",
        hashed_password=pw,
        full_name="Ops Admin B",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([admin_a, viewer_a, admin_b])
    db_session.flush()
    db_session.add_all([
        OrganizationMember(organization_id=org_a.id, user_id=admin_a.id, role="Admin", status="active"),
        OrganizationMember(organization_id=org_a.id, user_id=viewer_a.id, role="Viewer", status="active"),
        OrganizationMember(organization_id=org_b.id, user_id=admin_b.id, role="Admin", status="active"),
    ])
    db_session.commit()

    hdr_admin_a = {
        "Authorization": f"Bearer {client.post(f'{API_PREFIX}/auth/login', json={'email': admin_a.email, 'password': 'StrongPass!2026'}).json()['data']['access_token']}"
    }
    hdr_viewer_a = {
        "Authorization": f"Bearer {client.post(f'{API_PREFIX}/auth/login', json={'email': viewer_a.email, 'password': 'StrongPass!2026'}).json()['data']['access_token']}"
    }
    hdr_admin_b = {
        "Authorization": f"Bearer {client.post(f'{API_PREFIX}/auth/login', json={'email': admin_b.email, 'password': 'StrongPass!2026'}).json()['data']['access_token']}"
    }

    # Viewer cannot access admin-only diagnostics
    assert client.get(f"{API_PREFIX}/operations/summary", headers=hdr_viewer_a).status_code == 403
    assert client.get(f"{API_PREFIX}/operations/release-preflight", headers=hdr_viewer_a).status_code == 403

    # Admin B cannot access Org A operations summary
    assert client.get(f"{API_PREFIX}/operations/summary?organization_id={org_a.id}", headers=hdr_admin_b).status_code == 404

    # Seed Org A business data & Org B failed job (must NOT leak into Org A summary)
    ws_a = Workspace(id=str(uuid4()), organization_id=org_a.id, name="Ops WS A")
    ws_b = Workspace(id=str(uuid4()), organization_id=org_b.id, name="Ops WS B")
    db_session.add_all([ws_a, ws_b])
    db_session.flush()
    db_session.add(Tender(workspace_id=ws_a.id, title="Backup Tender", reference_number="BKP-1"))
    doc_b = Document(
        workspace_id=ws_b.id,
        original_filename="b.pdf",
        file_extension=".pdf",
        mime_type="application/pdf",
        file_size_bytes=10,
        checksum_sha256="b" * 64,
        storage_path="b.pdf",
        processing_status="failed",
    )
    db_session.add(doc_b)
    db_session.flush()
    db_session.add(ProcessingJob(document_id=doc_b.id, stage="parsing", status="failed"))
    db_session.commit()

    # Backup + isolated DB restore verification succeeds with real business records
    r_bkp = client.post(f"{API_PREFIX}/operations/backups/verify", headers=hdr_admin_a)
    assert r_bkp.status_code == 201
    assert r_bkp.json()["backup"]["restore_verified"] is True
    assert "business record" in r_bkp.json()["backup"]["restore_notes"]
    assert len(r_bkp.json()["backup"]["checksum_sha256"]) == 64

    # Release preflight checks DB connectivity & writable storage
    r_pre = client.get(f"{API_PREFIX}/operations/release-preflight", headers=hdr_admin_a)
    assert r_pre.status_code == 200
    assert r_pre.json()["ready_for_release"] is True
    check_names = {c["check"] for c in r_pre.json()["checks"]}
    assert {"database_connectivity", "storage_path_writable"}.issubset(check_names)

    # Operational summary reflects verified backup AND does not leak Org B's failed job
    r_sum = client.get(f"{API_PREFIX}/operations/summary", headers=hdr_admin_a)
    assert r_sum.status_code == 200
    assert r_sum.json()["jobs"]["failed"] == 0
    assert r_sum.json()["latest_backup"]["restore_verified"] is True
    assert OperationsService.get_release_preflight(db_session)["app_version"] == settings.APP_VERSION
