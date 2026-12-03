"""Phase 16: Enterprise Integrations, API Key Lifecycle, Signed Webhooks & Import/Export."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from backend.app.core.errors import EntityNotFoundError, SecurityError
from backend.app.infrastructure.database.models import (
    EnterpriseIntegration,
    IntegrationApiKey,
    Tender,
    WebhookDelivery,
    WebhookSubscription,
    Workspace,
)
from backend.app.integrations.procurement.base_connector import BaseProcurementConnector

SUPPORTED_INTEGRATION_CATEGORIES = {"erp", "crm", "dms", "idp", "bi", "procurement"}


class _SSRFValidator(BaseProcurementConnector):
    async def validate_configuration(self) -> bool:
        return True

    async def discover(self, limit: int = 1):
        return []

    async def fetch_details(self, external_id: str):
        return None

    async def health_check(self) -> bool:
        return True


class EnterpriseIntegrationService:
    """Manages enterprise integrations, hashed API keys, HMAC-signed webhooks, and validated imports."""

    @staticmethod
    def _validate_url(url: Optional[str]) -> None:
        if url:
            _SSRFValidator("enterprise-ssrf", {"endpoint_url": url}, {}).validate_security(url)

    @staticmethod
    def _hash_secret(raw: str) -> str:
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def register_integration(
        self,
        db: Session,
        organization_id: str,
        name: str,
        category: str,
        endpoint_url: Optional[str] = None,
        auth_strategy: str = "api_key",
        scopes: Optional[List[str]] = None,
        timeout_seconds: int = 15,
        max_retries: int = 3,
    ) -> EnterpriseIntegration:
        cat = category.strip().lower()
        if cat not in SUPPORTED_INTEGRATION_CATEGORIES:
            raise ValueError(f"Unsupported integration category '{category}'.")
        self._validate_url(endpoint_url)
        rec = EnterpriseIntegration(
            organization_id=organization_id,
            name=name.strip(),
            category=cat,
            endpoint_url=endpoint_url,
            auth_strategy=auth_strategy,
            scopes_json=scopes or [],
            timeout_seconds=max(1, min(120, timeout_seconds)),
            max_retries=max(0, min(10, max_retries)),
            health_status="untested",
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec

    def create_api_key(
        self,
        db: Session,
        organization_id: str,
        name: str,
        scopes: Optional[List[str]] = None,
        expires_in_days: Optional[int] = 90,
        created_by_user_id: Optional[str] = None,
    ) -> Tuple[IntegrationApiKey, str]:
        raw_secret = f"tf_live_{secrets.token_urlsafe(32)}"
        expires_at = (
            datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=expires_in_days)
            if expires_in_days
            else None
        )
        key = IntegrationApiKey(
            organization_id=organization_id,
            name=name.strip(),
            key_prefix=raw_secret[:12],
            key_hash=self._hash_secret(raw_secret),
            scopes_json=scopes or ["read:portfolio"],
            status="active",
            expires_at=expires_at,
            created_by_user_id=created_by_user_id,
        )
        db.add(key)
        db.commit()
        db.refresh(key)
        return key, raw_secret

    def rotate_api_key(
        self,
        db: Session,
        key_id: str,
        organization_id: str,
        user_id: Optional[str] = None,
    ) -> Tuple[IntegrationApiKey, str]:
        old = (
            db.query(IntegrationApiKey)
            .filter(IntegrationApiKey.id == key_id, IntegrationApiKey.organization_id == organization_id)
            .first()
        )
        if not old:
            raise EntityNotFoundError("API key not found.")
        old.status = "revoked"
        old.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
        new_key, raw = self.create_api_key(
            db=db,
            organization_id=organization_id,
            name=old.name,
            scopes=list(old.scopes_json or []),
            created_by_user_id=user_id,
        )
        return new_key, raw

    def revoke_api_key(self, db: Session, key_id: str, organization_id: str) -> IntegrationApiKey:
        key = (
            db.query(IntegrationApiKey)
            .filter(IntegrationApiKey.id == key_id, IntegrationApiKey.organization_id == organization_id)
            .first()
        )
        if not key:
            raise EntityNotFoundError("API key not found.")
        key.status = "revoked"
        key.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(key)
        return key

    def create_webhook_subscription(
        self,
        db: Session,
        organization_id: str,
        target_url: str,
        event_types: List[str],
    ) -> Tuple[WebhookSubscription, str]:
        self._validate_url(target_url)
        if not event_types:
            raise ValueError("At least one event_type is required.")
        raw_secret = f"whsec_{secrets.token_urlsafe(24)}"
        sub = WebhookSubscription(
            organization_id=organization_id,
            target_url=target_url,
            event_types_json=event_types,
            secret_hash=self._hash_secret(raw_secret),
            is_active=True,
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)
        return sub, raw_secret

    def revoke_webhook_subscription(self, db: Session, subscription_id: str, organization_id: str) -> WebhookSubscription:
        sub = (
            db.query(WebhookSubscription)
            .filter(WebhookSubscription.id == subscription_id, WebhookSubscription.organization_id == organization_id)
            .first()
        )
        if not sub:
            raise EntityNotFoundError("Webhook subscription not found.")
        sub.is_active = False
        sub.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(sub)
        return sub

    @staticmethod
    def sign_webhook_payload(secret: str, timestamp: int, payload: Dict[str, Any]) -> str:
        body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        msg = f"{timestamp}.{body}".encode("utf-8")
        digest = hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()
        return f"t={timestamp},v1={digest}"

    @staticmethod
    def verify_webhook_signature(
        secret: str,
        signature_header: str,
        payload: Dict[str, Any],
        now_ts: Optional[int] = None,
        max_skew_seconds: int = 300,
    ) -> bool:
        try:
            parts = dict(item.split("=", 1) for item in signature_header.split(","))
            ts = int(parts["t"])
            sig = parts["v1"]
        except Exception:
            return False
        current = now_ts if now_ts is not None else int(datetime.now(timezone.utc).timestamp())
        if abs(current - ts) > max_skew_seconds:
            return False
        expected = EnterpriseIntegrationService.sign_webhook_payload(secret, ts, payload)
        expected_sig = expected.split("v1=", 1)[1]
        return hmac.compare_digest(sig, expected_sig)

    def enqueue_webhook_delivery(
        self,
        db: Session,
        subscription_id: str,
        organization_id: str,
        event_type: str,
        payload: Dict[str, Any],
        idempotency_key: str,
        signing_secret: str,
    ) -> WebhookDelivery:
        sub = (
            db.query(WebhookSubscription)
            .filter(
                WebhookSubscription.id == subscription_id,
                WebhookSubscription.organization_id == organization_id,
            )
            .first()
        )
        if not sub:
            raise EntityNotFoundError("Webhook subscription not found.")
        if not sub.is_active:
            raise SecurityError("Webhook subscription has been revoked.")

        existing = (
            db.query(WebhookDelivery)
            .filter(
                WebhookDelivery.subscription_id == subscription_id,
                WebhookDelivery.idempotency_key == idempotency_key,
            )
            .first()
        )
        if existing:
            return existing

        ts = int(datetime.now(timezone.utc).timestamp())
        sig = self.sign_webhook_payload(signing_secret, ts, payload)
        delivery = WebhookDelivery(
            subscription_id=subscription_id,
            organization_id=organization_id,
            event_type=event_type,
            idempotency_key=idempotency_key,
            payload_json=payload,
            signature_header=sig,
            delivery_status="pending",
            attempt_count=0,
        )
        db.add(delivery)
        db.commit()
        db.refresh(delivery)
        return delivery

    def record_delivery_attempt(
        self,
        db: Session,
        delivery_id: str,
        organization_id: str,
        success: bool,
        response_status: Optional[int] = None,
        error_message: Optional[str] = None,
        max_attempts: int = 3,
    ) -> WebhookDelivery:
        deliv = (
            db.query(WebhookDelivery)
            .filter(WebhookDelivery.id == delivery_id, WebhookDelivery.organization_id == organization_id)
            .first()
        )
        if not deliv:
            raise EntityNotFoundError("Webhook delivery not found.")
        deliv.attempt_count += 1
        deliv.response_status = response_status
        deliv.last_error = error_message
        if success:
            deliv.delivery_status = "delivered"
            deliv.delivered_at = datetime.now(timezone.utc).replace(tzinfo=None)
        elif deliv.attempt_count >= max_attempts:
            deliv.delivery_status = "dead_letter"
        else:
            deliv.delivery_status = "failed"
        db.commit()
        db.refresh(deliv)
        return deliv

    def import_tenders_preview_or_commit(
        self,
        db: Session,
        organization_id: str,
        workspace_id: str,
        raw_content: str,
        fmt: str = "csv",
        commit: bool = False,
    ) -> Dict[str, Any]:
        ws = (
            db.query(Workspace)
            .filter(Workspace.id == workspace_id, Workspace.organization_id == organization_id)
            .first()
        )
        if not ws:
            raise EntityNotFoundError("Workspace not found for organization.")

        rows: List[Dict[str, Any]] = []
        if fmt.lower() == "json":
            parsed = json.loads(raw_content)
            if not isinstance(parsed, list):
                raise ValueError("JSON import payload must be a list of objects.")
            rows = parsed
        elif fmt.lower() == "csv":
            reader = csv.DictReader(io.StringIO(raw_content))
            rows = list(reader)
        else:
            raise ValueError("Supported import formats are 'csv' and 'json'.")

        valid_rows: List[Dict[str, Any]] = []
        errors: List[Dict[str, Any]] = []
        seen_refs = set()
        for idx, r in enumerate(rows, start=1):
            title = (r.get("title") or "").strip()
            ref = (r.get("reference_number") or "").strip() or None
            if not title:
                errors.append({"row": idx, "error": "Missing required 'title'."})
                continue
            if ref and ref in seen_refs:
                errors.append({"row": idx, "error": f"Duplicate reference_number '{ref}' in import."})
                continue
            if ref:
                seen_refs.add(ref)
            val_raw = r.get("estimated_value")
            est_val = None
            if val_raw not in (None, ""):
                try:
                    est_val = float(val_raw)
                    if est_val < 0:
                        raise ValueError("negative")
                except ValueError:
                    errors.append({"row": idx, "error": f"Invalid estimated_value '{val_raw}'."})
                    continue
            valid_rows.append({
                "title": title,
                "reference_number": ref,
                "issuing_authority": (r.get("issuing_authority") or "").strip() or None,
                "procurement_category": (r.get("procurement_category") or "").strip() or None,
                "estimated_value": est_val,
                "currency": (r.get("currency") or "USD").strip().upper(),
            })

        imported_ids: List[str] = []
        if commit:
            for item in valid_rows:
                t = Tender(workspace_id=ws.id, **item)
                db.add(t)
                db.flush()
                imported_ids.append(t.id)
            db.commit()

        return {
            "mode": "committed" if commit else "preview",
            "total_rows": len(rows),
            "valid_count": len(valid_rows),
            "error_count": len(errors),
            "errors": errors,
            "imported_tender_ids": imported_ids,
        }
