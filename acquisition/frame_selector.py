from __future__ import annotations

from typing import Iterable, Optional

import cv2
import numpy as np

from smartpark_pi.acquisition.base import Frame


def laplacian_score(image: np.ndarray) -> float:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def select_best_frame(frames: Iterable[Frame]) -> Optional[Frame]:
    best: Optional[Frame] = None
    best_score = -1.0
    for frame in frames:
        score = laplacian_score(frame.image)
        if score > best_score:
            best_score = score
            best = frame
    return best
