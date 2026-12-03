"""OCR provider registry driven by YAML configuration."""

from __future__ import annotations

from typing import Dict

from backend.app.core.config import settings
from backend.app.infrastructure.ocr.base import BaseOCRProvider
from backend.app.infrastructure.ocr.noop_provider import NoopOCRProvider
from backend.app.infrastructure.ocr.tesseract_provider import TesseractOCRProvider


class OCRRegistry:
    """Resolves configured OCR providers without hardcoding."""

    def __init__(self) -> None:
        self._providers: Dict[str, BaseOCRProvider] = {
            "tesseract": TesseractOCRProvider(),
            "none": NoopOCRProvider(),
        }

    def register(self, name: str, provider: BaseOCRProvider) -> None:
        self._providers[name.lower()] = provider

    def get_provider(self, name: str | None = None) -> BaseOCRProvider:
        ocr_cfg = getattr(settings, "_doc_yaml", {}).get("ocr", {})
        target = (name or ocr_cfg.get("provider", "none")).strip().lower()
        if target not in self._providers:
            raise ValueError(f"Unknown OCR provider: '{target}'")
        return self._providers[target]


ocr_registry = OCRRegistry()
