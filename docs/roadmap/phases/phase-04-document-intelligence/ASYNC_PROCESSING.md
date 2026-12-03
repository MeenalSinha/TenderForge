# Phase 4 — Asynchronous Processing Pipeline (TD-20)

`DocumentJobService` (`backend/app/services/document_job_service.py`) provides:
- Durable `ProcessingJob` rows (`queued -> in_progress -> completed | failed | cancelled`) with `progress_percent` (0 -> 10 -> 45 -> 75 -> 100).
- Idempotency via `idempotency_key` deduplication.
- Cancellation (`POST /documents/{id}/jobs/{job_id}/cancel`) and bounded retry (`POST /documents/{id}/jobs/{job_id}/retry`, `max_retries=3`).
- `recover_stale_jobs()` to mark orphaned `in_progress` jobs as `failed` on worker restart.
