"""Phase 13 Bid Finalization, Readiness Assessment, Package Integrity, & Handover Routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.dependencies.tenant import (
    resolve_bid_package,
    resolve_readiness_assessment,
    resolve_tender,
)
from backend.app.core.config import settings
from backend.app.core.errors import EntityNotFoundError, SecurityError
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.models import BidPackage, BidReadinessAssessment
from backend.app.infrastructure.database.session import get_db
from backend.app.services.bid_readiness_service import BidReadinessService
from backend.app.services.export_service import ExportService

router = APIRouter(tags=["Bid Finalization & Handover"])


class HandoverRequest(BaseModel):
    recipient_name: str = Field(..., min_length=2, max_length=255)
    handover_channel: str = Field(..., min_length=2, max_length=128)
    notes: Optional[str] = None


class RevokePackageRequest(BaseModel):
    reason: str = Field(..., min_length=5)


def _serialize_readiness(rec: BidReadinessAssessment) -> Dict[str, Any]:
    return {
        "id": rec.id,
        "tender_id": rec.tender_id,
        "proposal_id": rec.proposal_id,
        "proposal_version": rec.proposal_version,
        "overall_status": rec.overall_status,
        "passed_checks": rec.passed_checks,
        "failed_checks": rec.failed_checks,
        "warnings": rec.warnings,
        "blocking_reasons": rec.blocking_reasons,
        "source_references": rec.source_references,
        "policy_version": rec.policy_version,
        "is_superseded": rec.is_superseded,
        "created_at": rec.created_at.isoformat(),
    }


def _serialize_package(pkg: BidPackage) -> Dict[str, Any]:
    # Never expose raw server filesystem path
    return {
        "id": pkg.id,
        "tender_id": pkg.tender_id,
        "proposal_id": pkg.proposal_id,
        "proposal_version": pkg.proposal_version,
        "readiness_assessment_id": pkg.readiness_assessment_id,
        "package_version": pkg.package_version,
        "status": pkg.status,
        "archive_sha256": pkg.archive_sha256,
        "manifest_sha256": pkg.manifest_sha256,
        "manifest": pkg.manifest_json,
        "revoked_reason": pkg.revoked_reason,
        "created_at": pkg.created_at.isoformat(),
    }


@router.post("/tenders/{tender_id}/readiness-assessments", status_code=status.HTTP_201_CREATED)
def run_readiness_assessment(
    tender_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        resolve_tender(db, principal, tender_id)
    try:
        rec = BidReadinessService().assess_readiness(
            db=db,
            tender_id=tender_id,
            assessed_by_user_id=principal.user_id if isinstance(principal, Principal) else None,
        )
        return {"status": "success", "assessment": _serialize_readiness(rec)}
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/tenders/{tender_id}/readiness")
def get_latest_readiness(
    tender_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        resolve_tender(db, principal, tender_id)
    rec = (
        db.query(BidReadinessAssessment)
        .filter(BidReadinessAssessment.tender_id == tender_id)
        .order_by(BidReadinessAssessment.created_at.desc())
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No readiness assessment found.")
    return {"status": "success", "assessment": _serialize_readiness(rec)}


@router.get("/readiness-assessments/{assessment_id}")
def get_readiness_by_id(
    assessment_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    rec = resolve_readiness_assessment(db, principal, assessment_id)
    return {"status": "success", "assessment": _serialize_readiness(rec)}


@router.post("/tenders/{tender_id}/bid-packages", status_code=status.HTTP_201_CREATED)
def generate_bid_package(
    tender_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.APPROVER)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        resolve_tender(db, principal, tender_id)
    try:
        pkg = ExportService().generate_validated_bid_package(
            db=db,
            tender_id=tender_id,
            user_id=principal.user_id if isinstance(principal, Principal) else "system",
        )
        return {"status": "success", "package": _serialize_package(pkg)}
    except SecurityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/tenders/{tender_id}/bid-packages")
def list_bid_packages(
    tender_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        resolve_tender(db, principal, tender_id)
    pkgs = (
        db.query(BidPackage)
        .filter(BidPackage.tender_id == tender_id)
        .order_by(BidPackage.package_version.desc())
        .all()
    )
    return {"status": "success", "packages": [_serialize_package(p) for p in pkgs]}


@router.get("/bid-packages/{package_id}")
def get_bid_package(
    package_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    pkg = resolve_bid_package(db, principal, package_id)
    return {"status": "success", "package": _serialize_package(pkg)}


@router.get("/bid-packages/{package_id}/download")
def download_bid_package(
    package_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.REVIEWER)),
):
    pkg = resolve_bid_package(db, principal, package_id)
    if pkg.status in ("REVOKED", "SUPERSEDED"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Package cannot be downloaded in status '{pkg.status}'.")
    base_dir = Path(settings.STORAGE_LOCAL_PATH).resolve()
    pkg_path = (base_dir / pkg.storage_key).resolve()
    if not str(pkg_path).startswith(str(base_dir)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid package storage path.")
    if not pkg_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Package archive missing.")
    verification = ExportService().verify_package(db, package_id)
    if not verification.get("valid"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Package integrity verification failed: {verification.get('reason')}",
        )
    return FileResponse(
        path=str(pkg_path),
        filename=f"bid_package_v{pkg.package_version}.zip",
        media_type="application/zip",
    )


@router.post("/bid-packages/{package_id}/verify")
def verify_bid_package(
    package_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    resolve_bid_package(db, principal, package_id)
    return {"status": "success", "verification": ExportService().verify_package(db, package_id)}


@router.get("/bid-packages/{package_id}/handovers")
def list_package_handovers(
    package_id: str,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.VIEWER)),
) -> Dict[str, Any]:
    pkg = resolve_bid_package(db, principal, package_id)
    return {
        "status": "success",
        "handovers": [
            {
                "id": h.id,
                "package_id": h.package_id,
                "handed_over_by_user_id": h.handed_over_by_user_id,
                "recipient_name": h.recipient_name,
                "handover_channel": h.handover_channel,
                "notes": h.acknowledgement_notes,
                "handed_over_at": h.handed_over_at.isoformat(),
            }
            for h in pkg.handovers
        ],
    }


@router.post("/bid-packages/{package_id}/handover")
def handover_bid_package(
    package_id: str,
    payload: HandoverRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.APPROVER)),
) -> Dict[str, Any]:
    resolve_bid_package(db, principal, package_id)
    try:
        rec = ExportService().record_handover(
            db=db,
            package_id=package_id,
            user_id=principal.user_id if isinstance(principal, Principal) else "approver",
            recipient_name=payload.recipient_name,
            handover_channel=payload.handover_channel,
            notes=payload.notes,
        )
        return {
            "status": "success",
            "message": "Controlled human handover recorded. External buyer submission remains a manual human action outside TenderForge.",
            "handover": {
                "id": rec.id,
                "package_id": rec.package_id,
                "recipient_name": rec.recipient_name,
                "handover_channel": rec.handover_channel,
                "handed_over_at": rec.handed_over_at.isoformat(),
            },
        }
    except SecurityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/bid-packages/{package_id}/revoke")
def revoke_bid_package(
    package_id: str,
    payload: RevokePackageRequest,
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.APPROVER)),
) -> Dict[str, Any]:
    resolve_bid_package(db, principal, package_id)
    try:
        pkg = ExportService().revoke_package(db, package_id, payload.reason)
        return {"status": "success", "package": _serialize_package(pkg)}
    except SecurityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
