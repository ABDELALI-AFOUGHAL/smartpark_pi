from __future__ import annotations


class MatrixDisplay:
    def __init__(self) -> None:
        self._matrix = None

    def connect(self) -> None:
        try:
            from rgbmatrix import RGBMatrix  # type: ignore
        except ImportError as exc:
            raise RuntimeError("rgbmatrix library is required") from exc
        self._matrix = RGBMatrix()

    def show_places(self, available: int) -> None:
        if not self._matrix:
            raise RuntimeError("Display not connected")
        # Placeholder: draw text via RGBMatrix graphics.
        _ = available
