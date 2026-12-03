# Phase 4 — Pluggable OCR Architecture

Configured via `config/document_processing.yaml` under `ocr:`:
- `provider`: `"tesseract"` or `"none"`
- `languages`: `"eng"`
- `dpi`: `200`
- `min_confidence_warning`: `0.65`

`TesseractOCRProvider` checks `shutil.which("tesseract")` and `pytesseract`/`PIL`. When unavailable, `is_available()` returns `False` and `extract_page_text()` returns empty text with explicit warnings—never fabricating content.
