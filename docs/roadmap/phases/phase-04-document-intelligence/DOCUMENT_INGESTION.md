# Phase 4 — Document Ingestion & Versioning

`DocumentService` enforces:
- Non-empty payload & `MAX_UPLOAD_SIZE_BYTES` ceiling.
- Filename sanitization (`sanitize_filename`) and extension allowlist.
- Magic-byte signature check (`verify_file_signature`).
- SHA-256 checksum & workspace-scoped duplicate rejection (`DuplicateDocumentError`).
- `upload_new_version()` increments `Document.current_version`, rejects identical checksums, stores the new binary, and appends a `DocumentVersion` row.
