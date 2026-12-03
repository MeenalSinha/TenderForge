"""Phase 16 Tests: Enterprise Integrations, SSRF, API Keys, Signed Webhooks & Import Preview."""

from __future__ import annotations

from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.errors import SecurityError
from backend.app.core.security_auth import hash_password
from backend.app.infrastructure.database.models import (
    Organization,
    OrganizationMember,
    User,
    Workspace,
)
from backend.app.services.enterprise_integration_service import EnterpriseIntegrationService

API_PREFIX = settings.API_V1_PREFIX


def test_phase16_integrations_keys_hmac_webhooks_and_csv_import(client: TestClient, db_session: Session):
    org_a = Organization(id=str(uuid4()), name="P16 Org A", slug=f"p16-a-{uuid4().hex[:6]}")
    org_b = Organization(id=str(uuid4()), name="P16 Org B", slug=f"p16-b-{uuid4().hex[:6]}")
    db_session.add_all([org_a, org_b])
    db_session.flush()
    ws_a = Workspace(id=str(uuid4()), organization_id=org_a.id, name="P16 WS A")
    db_session.add(ws_a)
    db_session.flush()

    pw = hash_password("StrongPass!2026")
    admin_a = User(
        id=str(uuid4()),
        email=f"p16a_{uuid4().hex[:6]}@alpha.com",
        hashed_password=pw,
        full_name="Admin A",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    admin_b = User(
        id=str(uuid4()),
        email=f"p16b_{uuid4().hex[:6]}@beta.com",
        hashed_password=pw,
        full_name="Admin B",
        role="Admin",
        is_active=True,
        is_verified=True,
    )
    db_session.add_all([admin_a, admin_b])
    db_session.flush()
    db_session.add_all([
        OrganizationMember(organization_id=org_a.id, user_id=admin_a.id, role="Admin", status="active"),
        OrganizationMember(organization_id=org_b.id, user_id=admin_b.id, role="Admin", status="active"),
    ])
    db_session.commit()

    hdr_a = {
        "Authorization": f"Bearer {client.post(f'{API_PREFIX}/auth/login', json={'email': admin_a.email, 'password': 'StrongPass!2026'}).json()['data']['access_token']}"
    }
    hdr_b = {
        "Authorization": f"Bearer {client.post(f'{API_PREFIX}/auth/login', json={'email': admin_b.email, 'password': 'StrongPass!2026'}).json()['data']['access_token']}"
    }

    # SSRF block on localhost/private IP
    r_ssrf = client.post(
        f"{API_PREFIX}/enterprise-integrations",
        json={"name": "Bad ERP", "category": "erp", "endpoint_url": "http://127.0.0.1:8080/hook"},
        headers=hdr_a,
    )
    assert r_ssrf.status_code == 400

    # API key creation + rotation + never leaking secret in list
    r_key = client.post(
        f"{API_PREFIX}/enterprise-integrations/api-keys",
        json={"name": "BI Key", "scopes": ["read:portfolio"]},
        headers=hdr_a,
    )
    assert r_key.status_code == 201
    key_id = r_key.json()["api_key"]["id"]
    raw_key = r_key.json()["secret_once"]
    assert raw_key.startswith("tf_live_")

    # External endpoint accepts valid X-API-Key
    r_ext = client.get(f"{API_PREFIX}/enterprise-integrations/external/portfolio-summary", headers={"X-API-Key": raw_key})
    assert r_ext.status_code == 200
    assert r_ext.json()["organization_id"] == org_a.id

    r_list_keys = client.get(f"{API_PREFIX}/enterprise-integrations/api-keys", headers=hdr_a)
    assert "secret_once" not in str(r_list_keys.json())
    assert "key_hash" not in str(r_list_keys.json())

    assert client.post(f"{API_PREFIX}/enterprise-integrations/api-keys/{key_id}/rotate", headers=hdr_a).status_code == 200
    # Old rotated key is immediately rejected
    assert client.get(f"{API_PREFIX}/enterprise-integrations/external/portfolio-summary", headers={"X-API-Key": raw_key}).status_code == 401
    assert client.get(f"{API_PREFIX}/enterprise-integrations/api-keys?organization_id={org_a.id}", headers=hdr_b).status_code == 404

    # Signed webhook + replay protection + real HTTP dispatch + retry + dead-letter
    svc = EnterpriseIntegrationService()
    sig = svc.sign_webhook_payload("whsec_test", 1700000000, {"event": "bid.handed_over"})
    assert svc.verify_webhook_signature("whsec_test", sig, {"event": "bid.handed_over"}, now_ts=1700000050) is True
    assert svc.verify_webhook_signature("whsec_test", sig, {"event": "bid.handed_over"}, now_ts=1700001000) is False

    sub, wh_secret = svc.create_webhook_subscription(db_session, org_a.id, "https://example.com/hook", ["bid.handed_over"])
    deliv = svc.enqueue_webhook_delivery(
        db_session, sub.id, org_a.id, "bid.handed_over", {"tender_id": "t-1"}, "idem-1", wh_secret
    )
    ok_transport = httpx.MockTransport(lambda req: httpx.Response(200, json={"ok": True}))
    sent = svc.dispatch_webhook_delivery(db_session, deliv.id, org_a.id, wh_secret, transport=ok_transport)
    assert sent.delivery_status == "delivered"
    assert sent.response_status == 200

    # Failure -> dead_letter after max_attempts
    deliv2 = svc.enqueue_webhook_delivery(
        db_session, sub.id, org_a.id, "bid.handed_over", {"tender_id": "t-2"}, "idem-2", wh_secret
    )
    fail_transport = httpx.MockTransport(lambda req: httpx.Response(503))
    d_fail = svc.dispatch_webhook_delivery(db_session, deliv2.id, org_a.id, wh_secret, transport=fail_transport, max_attempts=1)
    assert d_fail.delivery_status == "dead_letter"

    # Revoked webhook rejects further dispatch
    svc.revoke_webhook_subscription(db_session, sub.id, org_a.id)
    with pytest.raises(SecurityError, match="revoked"):
        svc.dispatch_webhook_delivery(db_session, deliv2.id, org_a.id, wh_secret, transport=ok_transport)

    # CSV import preview & partial-failure handling
    csv_data = "title,reference_number,estimated_value\nValid Bid,REF-1,10000\n,REF-2,500\nBad Val,REF-3,-50\n"
    r_imp = client.post(
        f"{API_PREFIX}/enterprise-integrations/import/tenders",
        json={"workspace_id": ws_a.id, "raw_content": csv_data, "fmt": "csv", "commit": True},
        headers=hdr_a,
    )
    assert r_imp.status_code == 200
    assert r_imp.json()["valid_count"] == 1
    assert r_imp.json()["error_count"] == 2
