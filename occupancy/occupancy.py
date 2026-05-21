from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class SpotStatus:
    spot_id: str
    occupied: bool


class OccupancyEstimator:
    def __init__(self, model_path: str) -> None:
        self._model_path = model_path
        self._model = None

    def load(self) -> None:
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError("ultralytics is required") from exc
        self._model = YOLO(self._model_path)

    def classify(self, image: np.ndarray, spot_ids: Iterable[str]) -> list[SpotStatus]:
        if not self._model:
            raise RuntimeError("Estimator not loaded")
        # Placeholder: integration with a configured grid is required.
        return [SpotStatus(spot_id=spot_id, occupied=False) for spot_id in spot_ids]
