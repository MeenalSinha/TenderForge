# Phase 4 — Retrieval Architecture

`DocumentRetrievalService` (`backend/app/services/document_retrieval_service.py`):
- Strictly scoped to `Document.workspace_id == workspace_id` (enforcing tenant isolation).
- Computes BM25/TF-IDF-style relevance scores + exact phrase boost across `ExtractedContent` chunks.
- Returns `document_id`, `document_filename`, `document_version`, `page_number`, `start_char`, `end_char`, `section_title`, `block_type`, and formatted `citation`.
