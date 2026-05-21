from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np


@dataclass(frozen=True)
class OcrResult:
    text: str
    confidence: float


class PlateOCR:
    def __init__(self) -> None:
        self._reader = None

    def load(self) -> None:
        try:
            import easyocr
        except ImportError as exc:
            raise RuntimeError("easyocr is required") from exc
        self._reader = easyocr.Reader(["ar", "fr", "en"], gpu=False)

    def read_text(self, image: np.ndarray) -> Optional[OcrResult]:
        if not self._reader:
            raise RuntimeError("OCR not loaded")
        results = self._reader.readtext(image)
        if not results:
            return None
        text, confidence = results[0][1], float(results[0][2])
        return OcrResult(text=text, confidence=confidence)
