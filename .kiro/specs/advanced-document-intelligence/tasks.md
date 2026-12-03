# Tasks — Phase 4: Advanced Enterprise Document Intelligence Engine

- [ ] Audit existing document processing, OCR, and retrieval modules
- [ ] Add Alembic migration `007_phase4_document_intelligence.py` and update ORM models
- [ ] Implement pluggable OCR infrastructure (`backend/app/infrastructure/ocr/`)
- [ ] Enhance `PDFParser` for table extraction and OCR page integration
- [ ] Implement `DocumentJobService` for async processing, retry, cancel, and recovery
- [ ] Implement `DocumentService.upload_new_version()` and API endpoints
- [ ] Implement `DocumentRetrievalService` with tenant-isolated hybrid search
- [ ] Implement `prompt_security.py` for untrusted-document delimiters and injection detection
- [ ] Add unit, integration, large-document, and prompt-injection tests
- [ ] Run full regression suite and write Phase 4 documentation deliverables
