from __future__ import annotations

import threading
from typing import Callable


def start_daemon(target: Callable[[], None]) -> threading.Thread:
    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    return thread
