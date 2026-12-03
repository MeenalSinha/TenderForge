# Phase 4 — Requirements

1. **Secure Ingestion & Versioning**: Validate file size, extension, magic bytes, SHA-256 duplicates, and support `POST /documents/{id}/versions`.
2. **Multi-Format & Table Extraction**: Extract text, headings, page numbers, offsets, and structured tables across PDF, DOCX, CSV, XLSX, TXT.
3. **Pluggable OCR**: Provide `BaseOCRProvider`, `TesseractOCRProvider`, `NoopOCRProvider`, and `OCRRegistry` driven by `config/document_processing.yaml`; never fabricate missing OCR text.
4. **Async Processing (TD-20)**: Support `async_mode=True` with durable `ProcessingJob` state, progress %, idempotency keys, cancellation, bounded retries, and startup stale-job recovery.
5. **Tenant-Isolated Hybrid Retrieval**: Search `ExtractedContent` scoped by `workspace_id` with page/version citations.
6. **Prompt-Injection Defense**: Escape delimiter tags and wrap untrusted document text in `<untrusted_document_content>` before AI calls; flag injection patterns in metadata.
