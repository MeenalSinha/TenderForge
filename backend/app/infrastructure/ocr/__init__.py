"""Pluggable OCR infrastructure for TenderForge."""

from backend.app.infrastructure.ocr.base import BaseOCRProvider, OCRPageResult
from backend.app.infrastructure.ocr.registry import ocr_registry

__all__ = ["BaseOCRProvider", "OCRPageResult", "ocr_registry"]
