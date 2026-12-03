"""
Tender Management & Intelligence REST Endpoints.
"""

from __future__ import annotations

import asyncio
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.app.api.dependencies import (
    get_db,
    get_intelligence_service,
    get_tndr_service,
)
from backend.app.api.dependencies.tenant import resolve_workspace
from backend.app.api.schemas.common import ResponseEnvelope
from backend.app.api.schemas.tender import (
    TenderAnalysisRequest,
    TenderAnalysisResponse,
    TenderCreateRequest,
    TenderListResponse,
    TenderRequirementsGroupedResponse,
    TenderResponse,
)
from backend.app.core.logging import correlation_id_ctx
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.services.tender_intelligence_service import TenderIntelligenceService
from backend.app.services.tender_service import TenderService

router = APIRouter(prefix="/tenders", tags=["Tenders"])


@router.post(
    "",
    response_model=ResponseEnvelope[TenderResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a tender opportunity and optionally link documents",
)
def create_tender(
    payload: TenderCreateRequest,
    db: Session = Depends(get_db),
    service: TenderService = Depends(get_tndr_service),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> ResponseEnvelope[TenderResponse]:
    target_ws = payload.workspace_id
    if isinstance(principal, Principal):
        if target_ws:
            resolve_workspace(db, principal, target_ws)
        elif principal.workspace_ids:
            target_ws = principal.workspace_ids[0]

    tender = service.create_tender(
        title=payload.title,
        reference_number=payload.reference_number,
        issuing_authority=payload.issuing_authority,
        procurement_category=payload.procurement_category,
        estimated_value=payload.estimated_value,
        currency=payload.currency,
        submission_deadline=payload.submission_deadline,
        workspace_id=target_ws,
        document_ids=payload.document_ids,
        db=db,
    )

    return ResponseEnvelope[TenderResponse](
        success=True,
        status_code=status.HTTP_201_CREATED,
        message="Tender registered successfully.",
        data=TenderResponse.model_validate(tender),
        correlation_id=correlation_id_ctx.get(),
    )


@router.get(
    "",
    response_model=ResponseEnvelope[TenderListResponse],
    summary="List tenders with pagination",
)
def list_tenders(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    workspace_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    service: TenderService = Depends(get_tndr_service),
    principal: Principal = Depends(authenticate_user),
) -> ResponseEnvelope[TenderListResponse]:
    target_ws = workspace_id
    if isinstance(principal, Principal):
        if target_ws:
            resolve_workspace(db, principal, target_ws)
        elif principal.workspace_ids:
            target_ws = principal.workspace_ids[0]

    tenders, total = service.list_tenders(
        db=db,
        workspace_id=target_ws,
        skip=skip,
        limit=limit,
    )

    return ResponseEnvelope[TenderListResponse](
        success=True,
        status_code=status.HTTP_200_OK,
        message="Tenders retrieved successfully.",
        data=TenderListResponse(
            total=total,
            items=[TenderResponse.model_validate(t) for t in tenders],
        ),
        correlation_id=correlation_id_ctx.get(),
    )


@router.get(
    "/{tender_id}",
    response_model=ResponseEnvelope[TenderResponse],
    summary="Retrieve a single tender by ID",
)
def get_tender(
    tender_id: str,
    db: Session = Depends(get_db),
    service: TenderService = Depends(get_tndr_service),
    _principal: Principal = Depends(authenticate_user),
) -> ResponseEnvelope[TenderResponse]:
    tender = service.get_tender(db=db, tender_id=tender_id)
    if isinstance(_principal, Principal):
        resolve_workspace(db, _principal.to_dict(), tender.workspace_id)
    return ResponseEnvelope[TenderResponse](
        success=True,
        status_code=status.HTTP_200_OK,
        message="Tender retrieved successfully.",
        data=TenderResponse.model_validate(tender),
        correlation_id=correlation_id_ctx.get(),
    )


@router.post(
    "/{tender_id}/analyse",
    response_model=ResponseEnvelope[TenderAnalysisResponse],
    summary="Run AI-powered tender analysis and extract structured requirements",
)
def analyze_tender(
    tender_id: str,
    payload: TenderAnalysisRequest,
    db: Session = Depends(get_db),
    intel_service: TenderIntelligenceService = Depends(get_intelligence_service),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> ResponseEnvelope[TenderAnalysisResponse]:
    extra_kwargs = payload.model_dump() if payload is not None else {}
    result = asyncio.get_event_loop().run_until_complete(
        intel_service.analyze_tender(db=db, tender_id=tender_id, **extra_kwargs)
    )
    return ResponseEnvelope[TenderAnalysisResponse](
        success=True,
        status_code=status.HTTP_200_OK,
        message="Tender analysis complete.",
        data=TenderAnalysisResponse.model_validate(result),
        correlation_id=correlation_id_ctx.get(),
    )


@router.get(
    "/{tender_id}/requirements",
    response_model=ResponseEnvelope[TenderRequirementsGroupedResponse],
    summary="Retrieve structured requirements grouped by category",
)
def get_tender_requirements(
    tender_id: str,
    db: Session = Depends(get_db),
    service: TenderService = Depends(get_tndr_service),
    _principal: Principal = Depends(authenticate_user),
) -> ResponseEnvelope[TenderRequirementsGroupedResponse]:
    if isinstance(_principal, Principal):
        tender = service.get_tender(db=db, tender_id=tender_id)
        resolve_workspace(db, _principal.to_dict(), tender.workspace_id)
    grouped = service.get_tender_requirements(tender_id, db)
    return ResponseEnvelope[TenderRequirementsGroupedResponse](
        success=True,
        status_code=status.HTTP_200_OK,
        message="Tender requirements retrieved.",
        data=TenderRequirementsGroupedResponse.model_validate(grouped),
        correlation_id=correlation_id_ctx.get(),
    )


# Alias kept for backward compatibility with existing tests
get_tender_analysis = get_tender_requirements
