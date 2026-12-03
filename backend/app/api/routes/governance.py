"""Phase 17: Advanced Governance, Policy Versioning, Audit Chain, Legal Holds & Control Mapping Routes."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import resolve_organization
from backend.app.core.errors import EntityNotFoundError, SecurityError
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.models import (
    ComplianceControlMapping,
    GovernanceAuditEvent,
    GovernancePolicy,
    LegalHold,
    RoleDelegation,
)
from backend.app.infrastructure.database.session import get_db
from backend.app.services.governance_service import GovernanceService

router = APIRouter(prefix="/governance", tags=["Enterprise Governance"])


class UpsertPolicyRequest(BaseModel):
    policy_name: str = Field(..., min_length=2, max_length=128)
    rules: Dict[str, Any]
    change_reason: str = Field(..., min_length=3)
    organization_id: Optional[str] = None


class CreateDelegationRequest(BaseModel):
    delegate_user_id: str
    delegated_role: str
    scope: str = "organization"
    expires_at: datetime
    organization_id: Optional[str] = None


class LegalHoldRequest(BaseModel):
    resource_type: str
    resource_id: str
    reason: str = Field(..., min_length=3)
    organization_id: Optional[str] = None


class ControlMappingRequest(BaseModel):
    framework: str
    control_id: str
    control_title: str
    control_layer: str
    status: str = "mapped"
    evidence_id: Optional[str] = None
    notes: Optional[str] = None
    organization_id: Optional[str] = None


def _resolve_org(db: Session, principal: Principal, org_id: Optional[str]) -> str:
    resolved = org_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and resolved:
        resolve_organization(db, principal, resolved)
    if not resolved:
        raise HTTPException(status_code=400, detail="organization_id is required.")
    return resolved


@router.post("/policies", status_code=status.HTTP_201_CREATED)
def upsert_policy(
    payload: UpsertPolicyRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    pol = GovernanceService().upsert_policy(
        db=db,
        organization_id=org_id,
        policy_name=payload.policy_name,
        rules=payload.rules,
        user_id=principal.user_id if isinstance(principal, Principal) else "admin",
        change_reason=payload.change_reason,
    )
    return {
        "status": "success",
        "policy": {
            "id": pol.id,
            "policy_name": pol.policy_name,
            "version_number": pol.version_number,
            "rules": pol.rules_json,
            "is_active": pol.is_active,
            "created_at": pol.created_at.isoformat(),
        },
    }


@router.get("/policies")
def list_policies(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    pols = (
        db.query(GovernancePolicy)
        .filter(GovernancePolicy.organization_id == org_id)
        .order_by(GovernancePolicy.created_at.desc())
        .all()
    )
    return {
        "status": "success",
        "policies": [
            {
                "id": p.id,
                "policy_name": p.policy_name,
                "version_number": p.version_number,
                "rules": p.rules_json,
                "is_active": p.is_active,
                "change_reason": p.change_reason,
            }
            for p in pols
        ],
    }


@router.post("/delegations", status_code=status.HTTP_201_CREATED)
def create_delegation(
    payload: CreateDelegationRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    try:
        rec = GovernanceService().create_delegation(
            db=db,
            organization_id=org_id,
            delegator_user_id=principal.user_id if isinstance(principal, Principal) else "admin",
            delegate_user_id=payload.delegate_user_id,
            delegated_role=payload.delegated_role,
            scope=payload.scope,
            expires_at=payload.expires_at,
        )
        return {"status": "success", "delegation": {"id": rec.id, "delegated_role": rec.delegated_role}}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/delegations")
def list_delegations(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    items = db.query(RoleDelegation).filter(RoleDelegation.organization_id == org_id).all()
    return {
        "status": "success",
        "delegations": [
            {
                "id": d.id,
                "delegator_user_id": d.delegator_user_id,
                "delegate_user_id": d.delegate_user_id,
                "delegated_role": d.delegated_role,
                "scope": d.scope,
                "expires_at": d.expires_at.isoformat(),
            }
            for d in items
        ],
    }


@router.post("/legal-holds", status_code=status.HTTP_201_CREATED)
def place_legal_hold(
    payload: LegalHoldRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    hold = GovernanceService().place_legal_hold(
        db=db,
        organization_id=org_id,
        resource_type=payload.resource_type,
        resource_id=payload.resource_id,
        reason=payload.reason,
        user_id=principal.user_id if isinstance(principal, Principal) else "admin",
    )
    return {"status": "success", "legal_hold": {"id": hold.id, "is_active": hold.is_active}}


@router.post("/legal-holds/{hold_id}/release")
def release_legal_hold(
    hold_id: str,
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    try:
        hold = GovernanceService().release_legal_hold(
            db, hold_id, org_id, principal.user_id if isinstance(principal, Principal) else "admin"
        )
        return {"status": "success", "id": hold.id, "is_active": hold.is_active}
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/legal-holds")
def list_legal_holds(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    holds = db.query(LegalHold).filter(LegalHold.organization_id == org_id).all()
    return {
        "status": "success",
        "legal_holds": [
            {"id": h.id, "resource_type": h.resource_type, "resource_id": h.resource_id, "is_active": h.is_active}
            for h in holds
        ],
    }


@router.get("/audit-events")
def list_audit_events(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.REVIEWER)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    evs = (
        db.query(GovernanceAuditEvent)
        .filter(GovernanceAuditEvent.organization_id == org_id)
        .order_by(GovernanceAuditEvent.created_at.desc())
        .limit(100)
        .all()
    )
    chain = GovernanceService().verify_audit_chain(db, org_id)
    return {
        "status": "success",
        "chain_verification": chain,
        "events": [
            {
                "id": e.id,
                "action": e.action,
                "resource_type": e.resource_type,
                "resource_id": e.resource_id,
                "actor_user_id": e.actor_user_id,
                "event_hash": e.event_hash,
                "created_at": e.created_at.isoformat(),
            }
            for e in evs
        ],
    }


@router.post("/controls", status_code=status.HTTP_201_CREATED)
def map_compliance_control(
    payload: ControlMappingRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, payload.organization_id)
    try:
        rec = GovernanceService().map_compliance_control(
            db=db,
            organization_id=org_id,
            framework=payload.framework,
            control_id=payload.control_id,
            control_title=payload.control_title,
            control_layer=payload.control_layer,
            status=payload.status,
            evidence_id=payload.evidence_id,
            attested_by_user_id=principal.user_id if isinstance(principal, Principal) else None,
            notes=payload.notes,
        )
        return {"status": "success", "control": {"id": rec.id, "control_layer": rec.control_layer}}
    except (ValueError, SecurityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/controls")
def list_compliance_controls(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    items = db.query(ComplianceControlMapping).filter(ComplianceControlMapping.organization_id == org_id).all()
    return {
        "status": "success",
        "controls": [
            {
                "id": c.id,
                "framework": c.framework,
                "control_id": c.control_id,
                "control_title": c.control_title,
                "control_layer": c.control_layer,
                "status": c.status,
            }
            for c in items
        ],
    }
