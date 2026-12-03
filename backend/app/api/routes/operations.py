"""Phase 18 & 19: Operational Observability, Backup Verification & Release Preflight Routes."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import resolve_organization
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.session import get_db
from backend.app.services.operations_service import OperationsService

router = APIRouter(prefix="/operations", tags=["Operations & Release Readiness"])


def _resolve_org(db: Session, principal: Principal, org_id: Optional[str]) -> str:
    resolved = org_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and resolved:
        resolve_organization(db, principal, resolved)
    if not resolved:
        raise HTTPException(status_code=400, detail="organization_id is required.")
    return resolved


@router.get("/summary")
def get_operations_summary(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    return OperationsService().get_operational_summary(db, org_id)


@router.post("/backups/verify", status_code=status.HTTP_201_CREATED)
def run_backup_and_verify(
    organization_id: Optional[str] = None,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    org_id = _resolve_org(db, principal, organization_id)
    rec = OperationsService().create_and_verify_backup(
        db=db,
        organization_id=org_id,
        user_id=principal.user_id if isinstance(principal, Principal) else None,
    )
    return {
        "status": "success",
        "backup": {
            "id": rec.id,
            "checksum_sha256": rec.checksum_sha256,
            "restore_verified": rec.restore_verified,
            "restore_notes": rec.restore_notes,
            "created_at": rec.created_at.isoformat(),
        },
    }


@router.get("/release-preflight")
def get_release_preflight(
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.ADMIN)),
) -> Dict[str, Any]:
    return OperationsService.get_release_preflight(db)
