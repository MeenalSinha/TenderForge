# Phase 4 — Pre-Upgrade Audit: Document Intelligence

## Existing Capabilities Audited
- `DocumentService`: MIME/extension allowlist, magic-byte validation (`verify_file_signature`), SHA-256 checksum & duplicate detection, `DocumentVersion` v1, local storage adapter.
- `PDFParser`, `DocxParser`, `SpreadsheetParser`, `TxtParser`: Preserved `ParsedDocument` and `ParsedBlock` abstractions with page numbers and character offsets.
- `IntelligentSegmenter`: Preserved chunking with overlap and section titles.

## Gaps Identified
1. **TD-20**: `upload_and_register_document` executed `process_document` synchronously in the request thread; no job cancellation, retry, progress, or restart recovery.
2. **OCR**: `PDFParser` flagged `ocr_required=True` but had no pluggable OCR provider or page-level OCR extraction.
3. **PDF Tables**: `PDFParser` extracted page text only, without `find_tables()` structured table blocks.
4. **Versioning**: `DocumentVersion` existed in DB, but no `upload_new_version()` service or endpoint existed.
5. **Retrieval**: No hybrid tenant-isolated search service over `ExtractedContent`.
6. **Prompt Injection**: No untrusted-content delimiter wrapping or injection pattern detection.
