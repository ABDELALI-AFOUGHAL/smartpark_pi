from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol

import numpy as np


@dataclass(frozen=True)
class Frame:
    image: np.ndarray
    ts: float
    source: str


class FrameSource(Protocol):
    def start(self) -> None:
        ...

    def stop(self) -> None:
        ...

    def read(self) -> Optional[Frame]:
        ...
