"""No-op OCR provider when OCR is explicitly disabled."""

from __future__ import annotations

from backend.app.infrastructure.ocr.base import BaseOCRProvider, OCRPageResult


class NoopOCRProvider(BaseOCRProvider):
    """Explicit disabled OCR provider that never fabricates content."""

    name: str = "none"

    def is_available(self) -> bool:
        return False

    def extract_page_text(
        self,
        image_bytes: bytes,
        page_number: int,
        language: str = "eng",
    ) -> OCRPageResult:
        return OCRPageResult(
            page_number=page_number,
            text="",
            confidence=0.0,
            language=language,
            provider=self.name,
            available=False,
            warnings=["OCR provider is disabled ('none')."],
        )
