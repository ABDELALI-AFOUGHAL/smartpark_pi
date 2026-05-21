from __future__ import annotations

import threading
import time
from typing import Optional

import cv2
import numpy as np

from smartpark_pi.acquisition.base import Frame
from smartpark_pi.acquisition.frame_buffer import FrameBuffer


class RTSPSource:
    def __init__(
        self,
        url: str,
        source_name: str,
        buffer: FrameBuffer,
        fps: int = 5,
        backend: str = "ffmpeg",
        buffer_size: int = 1,
    ) -> None:
        self._url = url
        self._source_name = source_name
        self._buffer = buffer
        self._fps = fps
        self._backend = backend
        self._buffer_size = buffer_size
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def start(self) -> None:
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)

    def _loop(self) -> None:
        cap = self._open_capture()
        delay = 1.0 / max(1, self._fps)
        while self._running:
            ok, frame = cap.read()
            if ok:
                self._buffer.push(Frame(image=np.asarray(frame), ts=time.time(), source=self._source_name))
            time.sleep(delay)
        cap.release()

    def _open_capture(self) -> cv2.VideoCapture:
        backend = self._backend.lower()
        if backend == "gstreamer":
            cap = cv2.VideoCapture(self._url, cv2.CAP_GSTREAMER)
        elif backend == "ffmpeg":
            cap = cv2.VideoCapture(self._url, cv2.CAP_FFMPEG)
        else:
            cap = cv2.VideoCapture(self._url)

        cap.set(cv2.CAP_PROP_BUFFERSIZE, float(self._buffer_size))
        cap.set(cv2.CAP_PROP_FPS, float(self._fps))
        return cap
