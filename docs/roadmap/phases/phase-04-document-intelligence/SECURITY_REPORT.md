# Phase 4 — Security Report

- **Prompt Injection (`backend/app/core/prompt_security.py`)**:
  - `detect_prompt_injection` scans extracted chunks for instruction override, system prompt probing, role override, and tool hijacking; flags are stored in `ExtractedContent.metadata_json` and `ProcessingJob.metadata_json`.
  - `wrap_untrusted_document` escapes delimiter tags and wraps tender text in `<untrusted_document_content document_id="...">` before AI extraction in `TenderIntelligenceService`.
- **Tenant Isolation**: `GET /documents/search`, `POST /documents/{id}/versions`, `GET /documents/{id}/versions`, and job cancel/retry endpoints all enforce `resolve_workspace`.
