# Requirements — Phase 4: Advanced Enterprise Document Intelligence Engine

## 1. Document Ingestion & Versioning
- **REQ-4.1**: Support secure upload of PDF, DOCX, TXT, CSV, and XLSX with MIME, magic-byte, size, and SHA-256 duplicate checks.
- **REQ-4.2**: Support multi-version document uploads (`POST /documents/{id}/versions`), preserving historical `DocumentVersion` records and storage paths.

## 2. Extraction & Pluggable OCR
- **REQ-4.3**: Extract text, headings, page numbers, character offsets, and structured tables from PDF, DOCX, CSV, and XLSX.
- **REQ-4.4**: Provide a pluggable OCR provider interface (`BaseOCRProvider`) with configurable language, DPI, and confidence thresholds; never fabricate missing OCR content.

## 3. Asynchronous Processing Pipeline (TD-20)
- **REQ-4.5**: Support non-blocking asynchronous document processing with durable `ProcessingJob` state (`queued`, `in_progress`, `completed`, `failed`, `cancelled`), progress percentage, bounded retries, cancellation, and startup stale-job recovery.

## 4. Hybrid Retrieval & Prompt-Injection Defense
- **REQ-4.6**: Provide tenant-isolated hybrid document retrieval returning page/section/offset citations.
- **REQ-4.7**: Treat all uploaded documents as untrusted input; wrap content in escaped untrusted delimiters and flag injection patterns.
