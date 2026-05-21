from __future__ import annotations

import qrcode


def generate_qr(payload: str, path: str) -> None:
    img = qrcode.make(payload)
    img.save(path)
