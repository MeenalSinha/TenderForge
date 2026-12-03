"""
Tender Portfolio & Multi-Workspace Lifecycle API Routes for TenderForge.
"""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import (
    resolve_organization,
    resolve_tender,
    resolve_workspace,
)
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.session import get_db
from backend.app.services.portfolio_service import PortfolioService

router = APIRouter(tags=["Portfolio Management"])


class UpdateStageRequest(BaseModel):
    stage: str = Field(..., description="Target pipeline stage")
    notes: Optional[str] = None


@router.get("/workspaces/{workspace_id}/portfolio")
def get_portfolio_overview(
    workspace_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        resolve_workspace(db, principal, workspace_id)
    svc = PortfolioService(db)
    try:
        return svc.get_portfolio_overview(workspace_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/tenders/{tender_id}/stage")
def update_tender_stage(
    tender_id: str,
    payload: UpdateStageRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        resolve_tender(db, principal, tender_id)
    svc = PortfolioService(db)
    try:
        wf = svc.update_tender_stage(tender_id, payload.stage, payload.notes)
        return {
            "tender_id": wf.tender_id,
            "current_stage": wf.current_stage,
            "stage_history": wf.stage_history,
            "updated_at": wf.updated_at.isoformat(),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/portfolio/organization/intelligence")
def get_organization_portfolio_intelligence(
    organization_id: Optional[str] = None,
    category: Optional[str] = Query(None),
    buyer: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    days: Optional[int] = Query(None, ge=1, le=3650),
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = organization_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and org_id:
        resolve_organization(db, principal, org_id)
    if not org_id:
        raise HTTPException(status_code=400, detail="organization_id is required.")
    return PortfolioService(db).get_organization_portfolio_intelligence(
        db=db,
        organization_id=org_id,
        category=category if isinstance(category, str) else None,
        buyer=buyer if isinstance(buyer, str) else None,
        status_filter=status_filter if isinstance(status_filter, str) else None,
        days=days if isinstance(days, int) else None,
    )


@router.get("/portfolio/organization/strategic-plan")
def get_organization_strategic_plan(
    organization_id: Optional[str] = None,
    window_hours: int = Query(48, ge=1, le=720),
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    org_id = organization_id or (principal.org_id if isinstance(principal, Principal) else None)
    if isinstance(principal, Principal) and org_id:
        resolve_organization(db, principal, org_id)
    if not org_id:
        raise HTTPException(status_code=400, detail="organization_id is required.")
    return PortfolioService(db).get_strategic_bid_plan(db=db, organization_id=org_id, window_hours=window_hours)
