# Phase 4 — Architecture

- **Ingestion**: `backend/app/services/document_service.py`
- **Async Job Manager**: `backend/app/services/document_job_service.py`
- **Processing & Segmentation**: `backend/app/services/document_processing_service.py`, `backend/app/domain/documents/segmentation.py`
- **Parsers**: `backend/app/infrastructure/parsers/{pdf,docx,spreadsheet,txt}_parser.py`
- **OCR**: `backend/app/infrastructure/ocr/{base,tesseract_provider,noop_provider,registry}.py`
- **Retrieval**: `backend/app/services/document_retrieval_service.py`
- **Prompt Security**: `backend/app/core/prompt_security.py`
- **Migration**: `backend/alembic/versions/007_phase4_document_intelligence.py`
