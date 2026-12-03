"""
Document Management REST Endpoints.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi import status as http_status
from sqlalchemy.orm import Session

from backend.app.api.dependencies import get_db, get_doc_service
from backend.app.api.dependencies.tenant import resolve_workspace
from backend.app.api.schemas.common import ResponseEnvelope
from backend.app.api.schemas.document import (
    DocumentContentResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentStatusResponse,
)
from backend.app.core.logging import correlation_id_ctx
from backend.app.core.rbac import Principal, Role, authenticate_user, require_role
from backend.app.infrastructure.database.models import ProcessingJob
from backend.app.services.document_job_service import DocumentJobService
from backend.app.services.document_retrieval_service import DocumentRetrievalService
from backend.app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "",
    response_model=ResponseEnvelope[DocumentResponse],
    status_code=http_status.HTTP_201_CREATED,
    summary="Upload and register a tender or evidence document",
)
def upload_document(
    file: UploadFile = File(..., description="Document binary payload"),
    category: str = Form("tender_notice", description="Category: tender_notice, technical_rfp, financial_boq, evidence_cert"),
    workspace_id: Optional[str] = Form(None, description="Optional target workspace ID"),
    async_mode: bool = Form(False, description="Process document asynchronously in background"),
    idempotency_key: Optional[str] = Form(None, description="Optional job idempotency key"),
    background_tasks: BackgroundTasks = None,  # type: ignore[assignment]
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    principal: Principal = Depends(authenticate_user),
    # Minimum Author role required to ingest documents (coding-standards: role floors)
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> ResponseEnvelope[DocumentResponse]:
    is_async = async_mode if isinstance(async_mode, bool) else False
    idem_key = idempotency_key if isinstance(idempotency_key, str) else None
    target_ws = workspace_id
    if isinstance(principal, Principal):
        if target_ws:
            resolve_workspace(db, principal, target_ws)
        elif principal.workspace_ids:
            target_ws = principal.workspace_ids[0]

    file_bytes = file.file.read()
    doc = service.upload_and_register_document(
        file_bytes=file_bytes,
        original_filename=file.filename or "uploaded_document",
        content_type=file.content_type or "",
        workspace_id=target_ws,
        category=category,
        db=db,
        async_processing=is_async,
        idempotency_key=idem_key,
    )
    if is_async and background_tasks is not None:
        latest_job = (
            db.query(ProcessingJob)
            .filter(ProcessingJob.document_id == doc.id)
            .order_by(ProcessingJob.started_at.desc())
            .first()
        )
        if latest_job and latest_job.status == "queued":
            background_tasks.add_task(DocumentJobService.run_job_in_background, doc.id, latest_job.id)

    return ResponseEnvelope[DocumentResponse](
        success=True,
        status_code=http_status.HTTP_201_CREATED,
        message="Document queued for processing." if is_async else "Document uploaded and processed successfully.",
        data=DocumentResponse.model_validate(doc),
        correlation_id=correlation_id_ctx.get(),
    )


@router.get(
    "/search",
    summary="Hybrid tenant-isolated search across extracted document chunks",
)
def search_documents(
    q: str = Query(..., min_length=1),
    workspace_id: Optional[str] = Query(None),
    document_id: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    principal: Principal = Depends(authenticate_user),
) -> Dict[str, Any]:
    target_ws = workspace_id
    if isinstance(principal, Principal):
        if target_ws:
            resolve_workspace(db, principal, target_ws)
        elif principal.workspace_ids:
            target_ws = principal.workspace_ids[0]
    if not target_ws:
        raise HTTPException(status_code=400, detail="workspace_id is required.")

    retrieval = DocumentRetrievalService()
    hits = retrieval.search(
        db=db,
        workspace_id=target_ws,
        query=q,
        document_id=document_id,
        limit=limit,
    )
    return {"status": "success", "count": len(hits), "results": hits}


@router.get(
    "",
    response_model=ResponseEnvelope[DocumentListResponse],
    summary="List registered documents with filtering and pagination",
)
def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None),
    doc_status: Optional[str] = Query(None, alias="status"),
    workspace_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    principal: Principal = Depends(authenticate_user),
) -> ResponseEnvelope[DocumentListResponse]:
    target_ws = workspace_id
    if isinstance(principal, Principal):
        if target_ws:
            resolve_workspace(db, principal, target_ws)
        elif principal.workspace_ids:
            target_ws = principal.workspace_ids[0]
        else:
            raise HTTPException(status_code=400, detail="workspace_id is required.")

    docs, total = service.list_documents(
        db=db,
        workspace_id=target_ws,
        skip=skip,
        limit=limit,
        category=category,
        status=doc_status,
    )

    return ResponseEnvelope[DocumentListResponse](
        success=True,
        status_code=http_status.HTTP_200_OK,
        message="Documents retrieved successfully.",
        data=DocumentListResponse(
            total=total,
            items=[DocumentResponse.model_validate(d) for d in docs],
        ),
        correlation_id=correlation_id_ctx.get(),
    )


@router.get(
    "/{document_id}",
    response_model=ResponseEnvelope[DocumentResponse],
    summary="Retrieve document metadata by ID",
)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    _principal: Principal = Depends(authenticate_user),
) -> ResponseEnvelope[DocumentResponse]:
    doc = service.get_document_by_id(document_id, db)
    if isinstance(_principal, Principal):
        resolve_workspace(db, _principal.to_dict(), doc.workspace_id)
    return ResponseEnvelope[DocumentResponse](
        success=True,
        status_code=http_status.HTTP_200_OK,
        message="Document retrieved successfully.",
        data=DocumentResponse.model_validate(doc),
        correlation_id=correlation_id_ctx.get(),
    )


@router.get(
    "/{document_id}/content",
    response_model=ResponseEnvelope[DocumentContentResponse],
    summary="Retrieve extracted text blocks and segmented chunks with coordinates",
)
def get_document_content(
    document_id: str,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    _principal: Principal = Depends(authenticate_user),
) -> ResponseEnvelope[DocumentContentResponse]:
    if isinstance(_principal, Principal):
        doc = service.get_document_by_id(document_id, db)
        resolve_workspace(db, _principal.to_dict(), doc.workspace_id)
    content_data = service.get_document_content(document_id, db)
    return ResponseEnvelope[DocumentContentResponse](
        success=True,
        status_code=http_status.HTTP_200_OK,
        message="Document content retrieved successfully.",
        data=DocumentContentResponse.model_validate(content_data),
        correlation_id=correlation_id_ctx.get(),
    )


@router.get(
    "/{document_id}/status",
    response_model=ResponseEnvelope[DocumentStatusResponse],
    summary="Retrieve processing history and job stages for document",
)
def get_document_status(
    document_id: str,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    _principal: Principal = Depends(authenticate_user),
) -> ResponseEnvelope[DocumentStatusResponse]:
    if isinstance(_principal, Principal):
        doc = service.get_document_by_id(document_id, db)
        resolve_workspace(db, _principal.to_dict(), doc.workspace_id)
    status_data = service.get_processing_status(document_id, db)
    return ResponseEnvelope[DocumentStatusResponse](
        success=True,
        status_code=http_status.HTTP_200_OK,
        message="Document processing status retrieved successfully.",
        data=DocumentStatusResponse.model_validate(status_data),
        correlation_id=correlation_id_ctx.get(),
    )


@router.post(
    "/{document_id}/versions",
    response_model=ResponseEnvelope[DocumentResponse],
    status_code=http_status.HTTP_201_CREATED,
    summary="Upload a new version of an existing document",
)
def upload_document_version(
    document_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    async_mode: bool = Form(False),
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> ResponseEnvelope[DocumentResponse]:
    if isinstance(principal, Principal):
        existing = service.get_document_by_id(document_id, db)
        resolve_workspace(db, principal, existing.workspace_id)

    file_bytes = file.file.read()
    doc = service.upload_new_version(
        document_id=document_id,
        file_bytes=file_bytes,
        original_filename=file.filename or "uploaded_document",
        content_type=file.content_type or "",
        db=db,
        async_processing=async_mode,
    )
    if async_mode and background_tasks is not None:
        latest_job = (
            db.query(ProcessingJob)
            .filter(ProcessingJob.document_id == doc.id)
            .order_by(ProcessingJob.started_at.desc())
            .first()
        )
        if latest_job and latest_job.status == "queued":
            background_tasks.add_task(DocumentJobService.run_job_in_background, doc.id, latest_job.id)

    return ResponseEnvelope[DocumentResponse](
        success=True,
        status_code=http_status.HTTP_201_CREATED,
        message=f"Document updated to version {doc.current_version}.",
        data=DocumentResponse.model_validate(doc),
        correlation_id=correlation_id_ctx.get(),
    )


@router.get("/{document_id}/versions", summary="List document version history")
def list_document_versions(
    document_id: str,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    principal: Principal = Depends(authenticate_user),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        doc = service.get_document_by_id(document_id, db)
        resolve_workspace(db, principal, doc.workspace_id)
    versions = service.list_versions(db, document_id)
    return {
        "status": "success",
        "document_id": document_id,
        "versions": [
            {
                "id": v.id,
                "version_number": v.version_number,
                "checksum_sha256": v.checksum_sha256,
                "created_at": v.created_at.isoformat(),
            }
            for v in versions
        ],
    }


@router.post("/{document_id}/jobs/{job_id}/cancel", summary="Cancel a queued or running document job")
def cancel_document_job(
    document_id: str,
    job_id: str,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        doc = service.get_document_by_id(document_id, db)
        resolve_workspace(db, principal, doc.workspace_id)
    try:
        job = DocumentJobService.cancel_job(db, document_id, job_id)
        return {"status": "success", "job_id": job.id, "job_status": job.status}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{document_id}/jobs/{job_id}/retry", summary="Retry a failed document processing job")
def retry_document_job(
    document_id: str,
    job_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    service: DocumentService = Depends(get_doc_service),
    principal: Principal = Depends(authenticate_user),
    _role: str = Depends(require_role(Role.AUTHOR)),
) -> Dict[str, Any]:
    if isinstance(principal, Principal):
        doc = service.get_document_by_id(document_id, db)
        resolve_workspace(db, principal, doc.workspace_id)
    try:
        job = DocumentJobService.retry_job(db, document_id, job_id)
        if background_tasks is not None:
            background_tasks.add_task(DocumentJobService.run_job_in_background, document_id, job.id)
        return {"status": "success", "job_id": job.id, "job_status": job.status, "retry_count": job.retry_count}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
