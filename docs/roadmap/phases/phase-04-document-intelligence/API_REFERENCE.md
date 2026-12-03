# Phase 4 — API Reference & Frontend Guide

## New / Updated Endpoints (`/api/v1/documents`)
- `POST /documents` — Added optional `async_mode` (bool) and `idempotency_key` (str) form fields.
- `GET /documents/search?q=...&workspace_id=...` — Tenant-isolated hybrid search with citations.
- `POST /documents/{document_id}/versions` — Upload a new version of an existing document.
- `GET /documents/{document_id}/versions` — List document version history.
- `POST /documents/{document_id}/jobs/{job_id}/cancel` — Cancel a queued/running job.
- `POST /documents/{document_id}/jobs/{job_id}/retry` — Retry a failed job within `max_retries`.
