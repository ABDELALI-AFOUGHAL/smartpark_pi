from __future__ import annotations


class NfcReader:
    def __init__(self) -> None:
        self._spi = None

    def connect(self) -> None:
        try:
            import spidev
        except ImportError as exc:
            raise RuntimeError("spidev is required on Raspberry Pi") from exc
        self._spi = spidev.SpiDev()

    def read_uid(self) -> str | None:
        if not self._spi:
            raise RuntimeError("NFC reader not connected")
        # Placeholder: integrate RC522 driver.
        return None
