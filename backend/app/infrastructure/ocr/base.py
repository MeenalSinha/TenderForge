"""Base OCR Provider interface and structured result models."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List


@dataclass
class OCRPageResult:
    """Page-level OCR extraction result with explicit confidence and availability."""

    page_number: int
    text: str
    confidence: float
    language: str
    provider: str
    available: bool = True
    warnings: List[str] = field(default_factory=list)


class BaseOCRProvider(ABC):
    """Abstract contract for pluggable OCR engines."""

    name: str = "BaseOCR"

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if the underlying OCR engine/binary is usable."""
        pass

    @abstractmethod
    def extract_page_text(
        self,
        image_bytes: bytes,
        page_number: int,
        language: str = "eng",
    ) -> OCRPageResult:
        """Extract text from a rendered page image without fabricating missing text."""
        pass
