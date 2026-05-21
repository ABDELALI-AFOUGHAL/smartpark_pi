from __future__ import annotations

import time
from typing import Optional

import numpy as np

from smartpark_pi.acquisition.base import Frame


class PiCamera2Source:
    def __init__(self, camera_id: int, source_name: str) -> None:
        self._camera_id = camera_id
        self._source_name = source_name
        self._running = False
        self._camera = None

    def start(self) -> None:
        try:
            from picamera2 import Picamera2
        except ImportError as exc:
            raise RuntimeError("picamera2 is required on Raspberry Pi") from exc

        self._camera = Picamera2(self._camera_id)
        self._camera.configure(self._camera.create_preview_configuration())
        self._camera.start()
        self._running = True

    def stop(self) -> None:
        if self._camera:
            self._camera.stop()
            self._camera = None
        self._running = False

    def read(self) -> Optional[Frame]:
        if not self._running or not self._camera:
            return None
        array = self._camera.capture_array()
        return Frame(image=np.asarray(array), ts=time.time(), source=self._source_name)
