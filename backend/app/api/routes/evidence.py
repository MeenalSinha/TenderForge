"""
Evidence & Organization Profile API endpoints for TenderForge.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as http_status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import resolve_organization
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.session import get_db
from backend.app.services.evidence_service import EvidenceService

router = APIRouter(tags=["Evidence & Profiles"])
evidence_service = EvidenceService()


class OrganizationProfileRequest(BaseModel):
    legal_name: Optional[str] = None
    trade_name: Optional[str] = None
    registration_number: Optional[str] = None
    tax_id: Optional[str] = None
    jurisdiction: Optional[str] = None
    headquarters_address: Optional[str] = None
    primary_contact_name: Optional[str] = None
    primary_contact_email: Optional[str] = None
    financial_metrics: Optional[Dict[str, Any]] = None
    core_capabilities: Optional[List[str]] = None
    certifications: Optional[List[str]] = None


class CompanyEvidenceCreateRequest(BaseModel):
    title: str
    evidence_type: str
    issuer: Optional[str] = None
    reference_number: Optional[str] = None
    summary: Optional[str] = None
    extracted_data: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None


@router.post("/organizations/{organization_id}/profile", status_code=http_status.HTTP_200_OK)
def update_organization_profile(
    organization_id: str,
    payload: OrganizationProfileRequest,
    db: Session = Depends(get_db),
    _role: str = Depends(require_role(Role.AUTHOR)),
):
    profile = evidence_service.get_or_create_profile(
        db=db,
        organization_id=organization_id,
        profile_data=payload.model_dump(exclude_unset=True),
    )
    return {
        "status": "success",
        "data": {
            "id": profile.id,
            "organization_id": profile.organization_id,
            "legal_name": profile.legal_name,
            "registration_number": profile.registration_number,
            "tax_id": profile.tax_id,
            "financial_metrics": profile.financial_metrics,
            "certifications": profile.certifications,
            "capabilities": profile.core_capabilities,
        }
    }


@router.get("/organizations/{organization_id}/profile", status_code=http_status.HTTP_200_OK)
def get_organization_profile(
    organization_id: str,
    db: Session = Depends(get_db),
    _principal: Principal = Depends(authenticate_user),
):
    profile = evidence_service.get_or_create_profile(db=db, organization_id=organization_id)
    return {
        "status": "success",
        "data": {
            "id": profile.id,
            "organization_id": profile.organization_id,
            "legal_name": profile.legal_name,
            "registration_number": profile.registration_number,
            "tax_id": profile.tax_id,
            "financial_metrics": profile.financial_metrics,
            "certifications": profile.certifications,
            "capabilities": profile.core_capabilities,
        }
    }


@router.post("/organizations/{organization_id}/evidence", status_code=http_status.HTTP_201_CREATED)
def register_evidence(
    organization_id: str,
    payload: CompanyEvidenceCreateRequest,
    db: Session = Depends(get_db),
    _role: str = Depends(require_role(Role.AUTHOR)),
):
    ev = evidence_service.register_evidence(
        db=db,
        organization_id=organization_id,
        title=payload.title,
        evidence_type=payload.evidence_type,
        issuer=payload.issuer,
        reference_number=payload.reference_number,
        summary=payload.summary,
        extracted_data=payload.extracted_data,
        tags=payload.tags,
    )
    return {
        "status": "success",
        "data": {
            "id": ev.id,
            "title": ev.title,
            "evidence_type": ev.evidence_type,
            "issuer": ev.issuer,
            "status": ev.status,
            "tags": ev.tags,
        }
    }


@router.get("/organizations/{organization_id}/evidence", status_code=http_status.HTTP_200_OK)
def search_evidence(
    organization_id: str,
    query: Optional[str] = Query(None),
    evidence_type: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _principal: Principal = Depends(authenticate_user),
):
    if isinstance(_principal, Principal):
        resolve_organization(db, _principal.to_dict(), organization_id)
    results = evidence_service.search_evidence(
        db=db,
        organization_id=organization_id,
        query=query,
        evidence_type=evidence_type,
    )
    return {
        "status": "success",
        "count": len(results),
        "data": [
            {
                "id": e.id,
                "title": e.title,
                "evidence_type": e.evidence_type,
                "issuer": e.issuer,
                "status": e.status,
                "summary": e.summary,
                "tags": e.tags,
            }
            for e in results
        ]
    }


@router.get("/evidence/{evidence_id}", status_code=http_status.HTTP_200_OK)
def get_evidence_details(
    evidence_id: str,
    db: Session = Depends(get_db),
    _principal: Principal = Depends(authenticate_user),
):
    ev = evidence_service.get_evidence(db, evidence_id)
    if not ev:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=f"Evidence '{evidence_id}' not found.",
        )
    if isinstance(_principal, Principal):
        resolve_organization(db, _principal.to_dict(), ev.organization_id)
    return {
        "status": "success",
        "data": {
            "id": ev.id,
            "title": ev.title,
            "evidence_type": ev.evidence_type,
            "issuer": ev.issuer,
            "reference_number": ev.reference_number,
            "status": ev.status,
            "summary": ev.summary,
            "extracted_data": ev.extracted_data,
            "tags": ev.tags,
        }
    }


class EvidenceRevokeRequest(BaseModel):
    reason: str


class EvidenceSupersedeRequest(BaseModel):
    replacement_evidence_id: str
    reason: str = "Superseded by newer evidence."


@router.post("/evidence/{evidence_id}/revoke", status_code=http_status.HTTP_200_OK)
def revoke_evidence(
    evidence_id: str,
    payload: EvidenceRevokeRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.REVIEWER)),
):
    ev = evidence_service.get_evidence(db, evidence_id)
    if not ev:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Evidence not found.")
    if isinstance(principal, Principal):
        resolve_organization(db, principal.to_dict(), ev.organization_id)
    updated = evidence_service.revoke_evidence(db, evidence_id, payload.reason)
    return {"status": "success", "data": {"id": updated.id, "status": updated.status}}


@router.post("/evidence/{evidence_id}/supersede", status_code=http_status.HTTP_200_OK)
def supersede_evidence(
    evidence_id: str,
    payload: EvidenceSupersedeRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.REVIEWER)),
):
    ev = evidence_service.get_evidence(db, evidence_id)
    if not ev:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Evidence not found.")
    if isinstance(principal, Principal):
        resolve_organization(db, principal.to_dict(), ev.organization_id)
    updated = evidence_service.supersede_evidence(
        db, evidence_id, payload.replacement_evidence_id, payload.reason
    )
    return {"status": "success", "data": {"id": updated.id, "status": updated.status}}


@router.get("/evidence/{evidence_id}/integrity", status_code=http_status.HTTP_200_OK)
def get_evidence_integrity(
    evidence_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
):
    ev = evidence_service.get_evidence(db, evidence_id)
    if not ev:
        raise HTTPException(status_code=http_status.HTTP_404_NOT_FOUND, detail="Evidence not found.")
    if isinstance(principal, Principal):
        resolve_organization(db, principal.to_dict(), ev.organization_id)
    return {"status": "success", "data": evidence_service.verify_evidence_integrity(db, evidence_id)}


@router.post("/organizations/{organization_id}/evidence/audit-freshness", status_code=http_status.HTTP_200_OK)
def audit_organization_evidence_freshness(
    organization_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.REVIEWER)),
):
    if isinstance(principal, Principal):
        resolve_organization(db, principal.to_dict(), organization_id)
    from backend.app.services.advanced_prooflink_service import AdvancedProofLinkService

    report = AdvancedProofLinkService(db).audit_evidence_freshness(organization_id, db=db)
    return {"status": "success", "data": report}
