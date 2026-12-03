"""Tesseract OCR provider using pytesseract when installed."""

from __future__ import annotations

import io
import shutil
from typing import List

from backend.app.infrastructure.ocr.base import BaseOCRProvider, OCRPageResult


class TesseractOCRProvider(BaseOCRProvider):
    """Page-level OCR backed by Tesseract (never fabricates text if unavailable)."""

    name: str = "tesseract"

    def is_available(self) -> bool:
        if shutil.which("tesseract") is None:
            return False
        try:
            import pytesseract  # noqa: F401
            from PIL import Image  # noqa: F401
            return True
        except ImportError:
            return False

    def extract_page_text(
        self,
        image_bytes: bytes,
        page_number: int,
        language: str = "eng",
    ) -> OCRPageResult:
        if not self.is_available():
            return OCRPageResult(
                page_number=page_number,
                text="",
                confidence=0.0,
                language=language,
                provider=self.name,
                available=False,
                warnings=[
                    f"Page {page_number} requires OCR, but Tesseract engine is not installed."
                ],
            )

        try:
            import pytesseract
            from PIL import Image

            img = Image.open(io.BytesIO(image_bytes))
            data = pytesseract.image_to_data(
                img, lang=language, output_type=pytesseract.Output.DICT
            )
            words: List[str] = []
            confs: List[float] = []
            for word, conf in zip(data.get("text", []), data.get("conf", []), strict=False):
                cleaned = (word or "").strip()
                if cleaned:
                    words.append(cleaned)
                    try:
                        c_val = float(conf)
                        if c_val >= 0:
                            confs.append(c_val / 100.0)
                    except (TypeError, ValueError):
                        pass

            text = " ".join(words).strip()
            avg_conf = round(sum(confs) / len(confs), 4) if confs else 0.0
            warnings: List[str] = []
            if not text:
                warnings.append(f"OCR extracted no text on page {page_number}.")
            return OCRPageResult(
                page_number=page_number,
                text=text,
                confidence=avg_conf,
                language=language,
                provider=self.name,
                available=True,
                warnings=warnings,
            )
        except Exception as exc:
            return OCRPageResult(
                page_number=page_number,
                text="",
                confidence=0.0,
                language=language,
                provider=self.name,
                available=False,
                warnings=[f"OCR failed on page {page_number}: {exc}"],
            )
