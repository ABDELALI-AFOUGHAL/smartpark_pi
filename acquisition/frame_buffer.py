from __future__ import annotations

from collections import deque
from threading import Lock
from typing import Deque, Optional

from smartpark_pi.acquisition.base import Frame


class FrameBuffer:
    def __init__(self, maxlen: int) -> None:
        self._frames: Deque[Frame] = deque(maxlen=maxlen)
        self._lock = Lock()

    def push(self, frame: Frame) -> None:
        with self._lock:
            self._frames.append(frame)

    def latest(self) -> Optional[Frame]:
        with self._lock:
            if not self._frames:
                return None
            return self._frames[-1]

    def snapshot(self) -> list[Frame]:
        with self._lock:
            return list(self._frames)
