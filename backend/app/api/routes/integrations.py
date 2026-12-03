"""Phase 16: Enterprise Integrations, API Key Management, Signed Webhooks & Import/Export Routes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import resolve_organization, resolve_workspace
from backend.app.core.errors import EntityNotFoundError, SecurityError
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.models import (
    EnterpriseIntegration,
    IntegrationApiKey,
    WebhookDelivery,
    WebhookSubscription,
)
from backend.app.infrastructure.database.session import get_db
from backend.app.services.enterprise_integration_service import EnterpriseIntegrationService
from backend.app.services.portfolio_service import PortfolioService

router = APIRouter(prefix="/enterprise-integrations", tags=["Enterprise Integrations"])


class CreateIntegrationRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    category: str
    endpoint_url: Optional[str] = None
    auth_strategy: str = "api_key"
    scopes: List[str] = Field(default_factory=list)
    timeout_seconds: int = Field(default=15, ge=1, le=120)
    max_retries: int = Field(default=3, ge=0, le=10)
    organization_id: Optional[str] = None


class CreateApiKeyRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    scopes: List[str] = Field(default_factory=lambda: ["read:portfolio"])
    expires_in_days: Optional[int] = Field(default=90, ge=1, le=3650)
    organization_id: Optional[str] = None


class CreateWebhookRequest(BaseModel):
    target_url: str
    event_types: List[str] = Field(..., min_length=1)
    organization_id: Optional[str] = None


class ImportTendersRequest(BaseModel):
    workspace_id: str
    raw_content: str
    fmt: str = "csv"
    commit: bool = False
    default_currency: str = "USD"
    organization_id: Optional[str] = None


class DispatchWebhookRequest(BaseModel):
    event_type: str
    payload: Dict[str, Any]
    idempotency_key: str
    signing_secret: str
    organization_id: Optional[str] = None


def _resolve_org(db: Session, principal: Principal, org_id: Optional[str]) -> str:
    resolved = org_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and resolved:
        resolve_organization(db, principal, resolved)
    if not resolved:
        raise HTTPException(status_code=400, detail="organization_id is required.")
    return resolved


@router.post("", status_code=status.HTTP_201_CREATED)
def register_integration(
    payload: CreateIntegrationRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    try:
        rec = EnterpriseIntegrationService().register_integration(
            db=db,
            organization_id=org_id,
            name=payload.name,
            category=payload.category,
            endpoint_url=payload.endpoint_url,
            auth_strategy=payload.auth_strategy,
            scopes=payload.scopes,
            timeout_seconds=payload.timeout_seconds,
            max_retries=payload.max_retries,
        )
        return {
            "status": "success",
            "integration": {
                "id": rec.id,
                "name": rec.name,
                "category": rec.category,
                "endpoint_url": rec.endpoint_url,
                "health_status": rec.health_status,
                "scopes": rec.scopes_json,
                "created_at": rec.created_at.isoformat(),
            },
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("")
def list_integrations(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    items = (
        db.query(EnterpriseIntegration)
        .filter(EnterpriseIntegration.organization_id == org_id)
        .order_by(EnterpriseIntegration.created_at.desc())
        .all()
    )
    return {
        "status": "success",
        "integrations": [
            {
                "id": i.id,
                "name": i.name,
                "category": i.category,
                "endpoint_url": i.endpoint_url,
                "health_status": i.health_status,
                "scopes": i.scopes_json,
                "last_synced_at": i.last_synced_at.isoformat() if i.last_synced_at else None,
                "last_error": i.last_error,
            }
            for i in items
        ],
    }


@router.post("/api-keys", status_code=status.HTTP_201_CREATED)
def create_api_key(
    payload: CreateApiKeyRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    key, raw_secret = EnterpriseIntegrationService().create_api_key(
        db=db,
        organization_id=org_id,
        name=payload.name,
        scopes=payload.scopes,
        expires_in_days=payload.expires_in_days,
        created_by_user_id=principal.user_id if isinstance(principal, Principal) else None,
    )
    return {
        "status": "success",
        "api_key": {
            "id": key.id,
            "name": key.name,
            "key_prefix": key.key_prefix,
            "scopes": key.scopes_json,
            "status": key.status,
            "expires_at": key.expires_at.isoformat() if key.expires_at else None,
        },
        "secret_once": raw_secret,
    }


@router.get("/api-keys")
def list_api_keys(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    keys = db.query(IntegrationApiKey).filter(IntegrationApiKey.organization_id == org_id).all()
    return {
        "status": "success",
        "api_keys": [
            {
                "id": k.id,
                "name": k.name,
                "key_prefix": k.key_prefix,
                "scopes": k.scopes_json,
                "status": k.status,
                "expires_at": k.expires_at.isoformat() if k.expires_at else None,
            }
            for k in keys
        ],
    }


@router.post("/api-keys/{key_id}/rotate")
def rotate_api_key(
    key_id: str,
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    try:
        key, raw_secret = EnterpriseIntegrationService().rotate_api_key(
            db, key_id, org_id, user_id=principal.user_id if isinstance(principal, Principal) else None
        )
        return {"status": "success", "id": key.id, "key_prefix": key.key_prefix, "secret_once": raw_secret}
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/api-keys/{key_id}/revoke")
def revoke_api_key(
    key_id: str,
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    try:
        key = EnterpriseIntegrationService().revoke_api_key(db, key_id, org_id)
        return {"status": "success", "id": key.id, "key_status": key.status}
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/webhooks", status_code=status.HTTP_201_CREATED)
def create_webhook_subscription(
    payload: CreateWebhookRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    try:
        sub, secret = EnterpriseIntegrationService().create_webhook_subscription(
            db=db,
            organization_id=org_id,
            target_url=payload.target_url,
            event_types=payload.event_types,
        )
        return {
            "status": "success",
            "webhook": {
                "id": sub.id,
                "target_url": sub.target_url,
                "event_types": sub.event_types_json,
                "is_active": sub.is_active,
            },
            "signing_secret_once": secret,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/webhooks")
def list_webhooks(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    subs = db.query(WebhookSubscription).filter(WebhookSubscription.organization_id == org_id).all()
    deliveries = (
        db.query(WebhookDelivery)
        .filter(WebhookDelivery.organization_id == org_id)
        .order_by(WebhookDelivery.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "status": "success",
        "webhooks": [
            {"id": s.id, "target_url": s.target_url, "event_types": s.event_types_json, "is_active": s.is_active}
            for s in subs
        ],
        "deliveries": [
            {
                "id": d.id,
                "subscription_id": d.subscription_id,
                "event_type": d.event_type,
                "delivery_status": d.delivery_status,
                "attempt_count": d.attempt_count,
                "last_error": d.last_error,
            }
            for d in deliveries
        ],
    }


@router.post("/webhooks/{subscription_id}/revoke")
def revoke_webhook(
    subscription_id: str,
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    try:
        sub = EnterpriseIntegrationService().revoke_webhook_subscription(db, subscription_id, org_id)
        return {"status": "success", "id": sub.id, "is_active": sub.is_active}
    except (EntityNotFoundError, SecurityError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/webhooks/{subscription_id}/dispatch")
def dispatch_webhook_event(
    subscription_id: str,
    payload: DispatchWebhookRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    svc = EnterpriseIntegrationService()
    try:
        deliv = svc.enqueue_webhook_delivery(
            db=db,
            subscription_id=subscription_id,
            organization_id=org_id,
            event_type=payload.event_type,
            payload=payload.payload,
            idempotency_key=payload.idempotency_key,
            signing_secret=payload.signing_secret,
        )
        dispatched = svc.dispatch_webhook_delivery(
            db=db,
            delivery_id=deliv.id,
            organization_id=org_id,
            signing_secret=payload.signing_secret,
        )
        return {
            "status": "success",
            "delivery": {
                "id": dispatched.id,
                "delivery_status": dispatched.delivery_status,
                "attempt_count": dispatched.attempt_count,
                "response_status": dispatched.response_status,
                "last_error": dispatched.last_error,
            },
        }
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (SecurityError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/external/portfolio-summary")
def external_api_key_portfolio_summary(
    x_api_key: str = Header(..., alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    try:
        key = EnterpriseIntegrationService().authenticate_api_key(
            db=db, raw_key=x_api_key, required_scope="read:portfolio"
        )
    except SecurityError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    return PortfolioService(db).get_organization_portfolio_intelligence(db, key.organization_id)


@router.post("/import/tenders")
def import_tenders(
    payload: ImportTendersRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    if isinstance(principal, Principal):
        resolve_workspace(db, principal, payload.workspace_id)
    try:
        return EnterpriseIntegrationService().import_tenders_preview_or_commit(
            db=db,
            organization_id=org_id,
            workspace_id=payload.workspace_id,
            raw_content=payload.raw_content,
            fmt=payload.fmt,
            commit=payload.commit,
            default_currency=payload.default_currency,
        )
    except (ValueError, EntityNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
