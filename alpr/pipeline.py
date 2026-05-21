from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

import cv2
import numpy as np

from smartpark_pi.acquisition.base import Frame
from smartpark_pi.alpr.detector import PlateDetector, PlateBox, crop_box
from smartpark_pi.alpr.ocr import PlateOCR, OcrResult
from smartpark_pi.alpr.postprocess import best_match, normalize_plate


@dataclass(frozen=True)
class AlprResult:
    raw_text: str
    plate: Optional[str]
    confidence: float
    box: PlateBox


class ALPRPipeline:
    def __init__(self, detector: PlateDetector, ocr: PlateOCR) -> None:
        self._detector = detector
        self._ocr = ocr

    def run(self, frame: Frame, known_plates: Iterable[str]) -> Optional[AlprResult]:
        box = self._detector.detect(frame.image)
        if not box:
            return None

        crop = crop_box(frame.image, box)
        warp = self._warp_plate(crop)
        ocr = self._ocr.read_text(warp)
        if not ocr:
            return None

        normalized = normalize_plate(ocr.text)
        if normalized and known_plates:
            normalized, _ = best_match(normalized, known_plates)
        return AlprResult(raw_text=ocr.text, plate=normalized, confidence=ocr.confidence, box=box)

    def _warp_plate(self, image: np.ndarray) -> np.ndarray:
        resized = cv2.resize(image, None, fx=4, fy=4, interpolation=cv2.INTER_LANCZOS4)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        _, thresh = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        kernel = np.ones((3, 3), np.uint8)
        morph = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        return morph
