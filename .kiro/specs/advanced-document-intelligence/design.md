# Design — Phase 4: Advanced Enterprise Document Intelligence Engine

## Architecture Overview
1. **Storage & Ingestion (`DocumentService`)**: Preserves existing validation + adds `upload_new_version()` incrementing `Document.current_version` and creating a `DocumentVersion` row.
2. **Parsers & OCR (`backend/app/infrastructure/parsers/`, `backend/app/infrastructure/ocr/`)**:
   - `PDFParser` extracts page text and tables (`find_tables()`), tagging `block_type="table"` and storing `table_data` in `ExtractedContent.metadata_json`.
   - `OCRRegistry` resolves `tesseract` or `none` from `config/document_processing.yaml`. Low-text pages trigger page-level rasterization and OCR with confidence metadata.
3. **Async Pipeline (`DocumentJobService`)**:
   - `enqueue_processing(document_id, db)` creates a `ProcessingJob` (`status="queued"`) and dispatches background execution using FastAPI `BackgroundTasks` (with independent `SessionLocal()` session) or synchronous mode for deterministic unit tests.
   - `recover_stale_jobs(db)` transitions orphaned `in_progress` jobs to `failed` on startup.
4. **Retrieval (`DocumentRetrievalService`)**:
   - Tenant-scoped (`workspace_id`) keyword + BM25-style scoring over `ExtractedContent`, returning provenance citations.
5. **Prompt-Injection Defense (`backend/app/core/prompt_security.py`)**:
   - `wrap_untrusted_document(text, document_id)` escapes delimiter tags and wraps content in `<untrusted_document_content>`.
   - `detect_prompt_injection(text)` records suspicious patterns in chunk metadata without mutating source text.

## Database Changes (Migration 007)
- `documents.current_version` (Integer, default 1)
- `processing_jobs.progress_percent` (Integer, default 0), `max_retries` (Integer, default 3), `idempotency_key` (String(128)), `cancelled_at` (DateTime)
- `extracted_contents.block_type` (String(32), default "text"), `metadata_json` (JSON)
