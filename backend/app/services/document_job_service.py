"""Asynchronous Document Processing Job Manager (addresses TD-20)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from backend.app.core.logging import get_logger
from backend.app.infrastructure.database.models import Document, ProcessingJob
from backend.app.infrastructure.database.session import SessionLocal
from backend.app.services.document_processing_service import DocumentProcessingService

logger = get_logger(__name__)


class DocumentJobService:
    """Manages durable document processing jobs, retries, cancellation, and recovery."""

    @staticmethod
    def enqueue_job(
        db: Session,
        document_id: str,
        stage: str = "parsing_and_segmentation",
        idempotency_key: Optional[str] = None,
        max_retries: int = 3,
    ) -> ProcessingJob:
        """Create a queued processing job or return an existing idempotent job."""
        if idempotency_key:
            existing = (
                db.query(ProcessingJob)
                .filter(
                    ProcessingJob.document_id == document_id,
                    ProcessingJob.idempotency_key == idempotency_key,
                )
                .first()
            )
            if existing:
                return existing

        doc = db.query(Document).filter(Document.id == document_id).first()
        if doc:
            doc.processing_status = "queued"

        job = ProcessingJob(
            document_id=document_id,
            stage=stage,
            status="queued",
            progress_percent=0,
            max_retries=max_retries,
            idempotency_key=idempotency_key,
            started_at=datetime.now(timezone.utc),
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def run_job_in_background(document_id: str, job_id: str) -> None:
        """Background worker entrypoint using an isolated DB session."""
        db = SessionLocal()
        try:
            job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
            doc = db.query(Document).filter(Document.id == document_id).first()
            if not job or not doc:
                return
            if job.status == "cancelled":
                return

            processing_svc = DocumentProcessingService()
            processing_svc.process_document(doc, db, existing_job=job)
        except Exception as exc:
            logger.error(f"Background job {job_id} for document {document_id} failed: {exc}")
        finally:
            db.close()

    @staticmethod
    def cancel_job(db: Session, document_id: str, job_id: str) -> ProcessingJob:
        """Cancel a queued or in-progress processing job."""
        job = (
            db.query(ProcessingJob)
            .filter(ProcessingJob.id == job_id, ProcessingJob.document_id == document_id)
            .first()
        )
        if not job:
            raise ValueError(f"Processing job '{job_id}' not found.")
        if job.status in ("completed", "failed", "cancelled"):
            raise ValueError(f"Cannot cancel job in terminal status '{job.status}'.")

        job.status = "cancelled"
        job.cancelled_at = datetime.now(timezone.utc)
        job.completed_at = datetime.now(timezone.utc)
        doc = db.query(Document).filter(Document.id == document_id).first()
        if doc and doc.processing_status in ("queued", "pending", "parsing"):
            doc.processing_status = "cancelled"
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def retry_job(db: Session, document_id: str, job_id: str) -> ProcessingJob:
        """Re-queue a failed processing job if within max_retries."""
        job = (
            db.query(ProcessingJob)
            .filter(ProcessingJob.id == job_id, ProcessingJob.document_id == document_id)
            .first()
        )
        if not job:
            raise ValueError(f"Processing job '{job_id}' not found.")
        if job.status != "failed":
            raise ValueError("Only failed jobs can be retried.")
        if job.retry_count >= job.max_retries:
            raise ValueError(f"Maximum retry count ({job.max_retries}) reached.")

        job.retry_count += 1
        job.status = "queued"
        job.progress_percent = 0
        job.error_message = None
        job.completed_at = None
        doc = db.query(Document).filter(Document.id == document_id).first()
        if doc:
            doc.processing_status = "queued"
            doc.error_message = None
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def recover_stale_jobs(db: Session) -> int:
        """Mark orphaned in_progress jobs as failed after process restart."""
        stale = db.query(ProcessingJob).filter(ProcessingJob.status == "in_progress").all()
        now = datetime.now(timezone.utc)
        for job in stale:
            job.status = "failed"
            job.error_message = "Interrupted by process restart; eligible for retry."
            job.completed_at = now
            doc = db.query(Document).filter(Document.id == job.document_id).first()
            if doc and doc.processing_status != "parsed":
                doc.processing_status = "failed"
                doc.error_message = job.error_message
        if stale:
            db.commit()
        return len(stale)
