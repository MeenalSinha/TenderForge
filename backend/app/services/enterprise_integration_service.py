"""Phase 16: Enterprise Integrations, API Key Lifecycle, Signed Webhooks & Import/Export."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Tuple

import httpx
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
from backend.app.services.bid_outcome_service import SUPPORTED_ISO_CURRENCIES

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

    def authenticate_api_key(
        self,
        db: Session,
        raw_key: str,
        required_scope: Optional[str] = None,
    ) -> IntegrationApiKey:
        """Authenticate an incoming X-API-Key against SHA-256 hash, expiry, status, and scope."""
        if not raw_key or not raw_key.startswith("tf_live_"):
            raise SecurityError("Invalid API key format.")
        key_hash = self._hash_secret(raw_key)
        key = db.query(IntegrationApiKey).filter(IntegrationApiKey.key_hash == key_hash).first()
        if not key:
            raise SecurityError("Invalid API key.")
        if key.status != "active":
            raise SecurityError(f"API key is '{key.status}'.")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if key.expires_at is not None and key.expires_at < now:
            key.status = "expired"
            db.commit()
            raise SecurityError("API key has expired.")
        if required_scope and required_scope not in (key.scopes_json or []):
            raise SecurityError(f"API key lacks required scope '{required_scope}'.")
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
        if sub.secret_hash and not hmac.compare_digest(self._hash_secret(signing_secret), sub.secret_hash):
            raise SecurityError("Webhook signing_secret does not match subscription secret.")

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

    def dispatch_webhook_delivery(
        self,
        db: Session,
        delivery_id: str,
        organization_id: str,
        signing_secret: str,
        transport: Optional[httpx.BaseTransport] = None,
        max_attempts: int = 3,
    ) -> WebhookDelivery:
        """Dispatch a persisted webhook delivery over HTTP with SSRF re-validation & HMAC signing."""
        deliv = (
            db.query(WebhookDelivery)
            .filter(WebhookDelivery.id == delivery_id, WebhookDelivery.organization_id == organization_id)
            .first()
        )
        if not deliv:
            raise EntityNotFoundError("Webhook delivery not found.")
        if deliv.delivery_status == "delivered":
            return deliv

        sub = (
            db.query(WebhookSubscription)
            .filter(
                WebhookSubscription.id == deliv.subscription_id,
                WebhookSubscription.organization_id == organization_id,
            )
            .first()
        )
        if not sub or not sub.is_active:
            raise SecurityError("Webhook subscription is missing or revoked.")
        if sub.secret_hash and not hmac.compare_digest(self._hash_secret(signing_secret), sub.secret_hash):
            raise SecurityError("Webhook signing_secret does not match subscription secret.")

        # Re-validate destination URL at dispatch time to block DNS rebinding / SSRF
        self._validate_url(sub.target_url)

        ts = int(datetime.now(timezone.utc).timestamp())
        sig = self.sign_webhook_payload(signing_secret, ts, deliv.payload_json)
        deliv.signature_header = sig

        try:
            with httpx.Client(timeout=10.0, follow_redirects=False, transport=transport) as client:
                resp = client.post(
                    sub.target_url,
                    json=deliv.payload_json,
                    headers={
                        "X-TenderForge-Signature": sig,
                        "X-TenderForge-Event": deliv.event_type,
                        "X-TenderForge-Delivery": deliv.id,
                    },
                )
            ok = 200 <= resp.status_code < 300
            return self.record_delivery_attempt(
                db=db,
                delivery_id=deliv.id,
                organization_id=organization_id,
                success=ok,
                response_status=resp.status_code,
                error_message=None if ok else f"HTTP {resp.status_code}",
                max_attempts=max_attempts,
            )
        except Exception as exc:
            return self.record_delivery_attempt(
                db=db,
                delivery_id=deliv.id,
                organization_id=organization_id,
                success=False,
                response_status=None,
                error_message=str(exc),
                max_attempts=max_attempts,
            )

    def import_tenders_preview_or_commit(
        self,
        db: Session,
        organization_id: str,
        workspace_id: str,
        raw_content: str,
        fmt: str = "csv",
        commit: bool = False,
        default_currency: str = "USD",
    ) -> Dict[str, Any]:
        ws = (
            db.query(Workspace)
            .filter(Workspace.id == workspace_id, Workspace.organization_id == organization_id)
            .first()
        )
        if not ws:
            raise EntityNotFoundError("Workspace not found for organization.")

        norm_default_curr = (default_currency or "USD").strip().upper()
        if norm_default_curr not in SUPPORTED_ISO_CURRENCIES:
            raise ValueError(f"Unsupported default currency '{default_currency}'.")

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
            row_curr = (r.get("currency") or norm_default_curr).strip().upper()
            if row_curr not in SUPPORTED_ISO_CURRENCIES:
                errors.append({"row": idx, "error": f"Unsupported ISO currency '{row_curr}'."})
                continue
            val_raw = r.get("estimated_value")
            est_val = None
            if val_raw not in (None, ""):
                try:
                    dec_val = Decimal(str(val_raw).strip())
                    if dec_val < Decimal("0"):
                        raise InvalidOperation("negative")
                    est_val = float(dec_val.quantize(Decimal("0.01")))
                except (InvalidOperation, ValueError):
                    errors.append({"row": idx, "error": f"Invalid estimated_value '{val_raw}'."})
                    continue
            valid_rows.append({
                "title": title,
                "reference_number": ref,
                "issuing_authority": (r.get("issuing_authority") or "").strip() or None,
                "procurement_category": (r.get("procurement_category") or "").strip() or None,
                "estimated_value": est_val,
                "currency": row_curr,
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
