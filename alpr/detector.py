from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np


@dataclass(frozen=True)
class PlateBox:
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float


class PlateDetector:
    def __init__(self, model_path: str) -> None:
        self._model_path = model_path
        self._model = None

    def load(self) -> None:
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError("ultralytics is required") from exc
        self._model = YOLO(self._model_path)

    def detect(self, image: np.ndarray) -> Optional[PlateBox]:
        if not self._model:
            raise RuntimeError("Detector not loaded")
        results = self._model.predict(image, verbose=False)
        if not results:
            return None
        boxes = results[0].boxes
        if boxes is None or len(boxes) == 0:
            return None
        best = max(boxes, key=lambda b: float(b.conf))
        x1, y1, x2, y2 = [int(v) for v in best.xyxy[0].tolist()]
        return PlateBox(x1=x1, y1=y1, x2=x2, y2=y2, confidence=float(best.conf))


def crop_box(image: np.ndarray, box: PlateBox) -> np.ndarray:
    return image[box.y1:box.y2, box.x1:box.x2]
