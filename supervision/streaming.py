from __future__ import annotations

import time
from typing import Generator, Optional, Tuple

import cv2


class StreamConfig:
    def __init__(
        self,
        url: str,
        fps: int = 5,
        backend: str = "ffmpeg",
        buffer_size: int = 1,
        size: Optional[Tuple[int, int]] = None,
    ) -> None:
        self.url = url
        self.fps = fps
        self.backend = backend
        self.buffer_size = buffer_size
        self.size = size


def mjpeg_stream(config: StreamConfig) -> Generator[bytes, None, None]:
    cap = _open_capture(config)
    if not cap or not cap.isOpened():
        raise RuntimeError("Stream not available")

    delay = 1.0 / max(1, config.fps)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                time.sleep(delay)
                continue
            if config.size:
                frame = cv2.resize(frame, config.size)
            ok, buffer = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
            if not ok:
                continue
            payload = buffer.tobytes()
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n"
                b"Content-Length: " + str(len(payload)).encode("ascii") + b"\r\n\r\n" + payload + b"\r\n"
            )
            time.sleep(delay)
    finally:
        cap.release()


def _open_capture(config: StreamConfig) -> Optional[cv2.VideoCapture]:
    backend = config.backend.lower()
    if backend == "gstreamer":
        cap = cv2.VideoCapture(config.url, cv2.CAP_GSTREAMER)
    elif backend == "ffmpeg":
        cap = cv2.VideoCapture(config.url, cv2.CAP_FFMPEG)
    else:
        cap = cv2.VideoCapture(config.url)

    cap.set(cv2.CAP_PROP_BUFFERSIZE, float(config.buffer_size))
    cap.set(cv2.CAP_PROP_FPS, float(config.fps))
    return cap
