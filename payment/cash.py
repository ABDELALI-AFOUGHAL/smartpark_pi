from __future__ import annotations


class CashAcceptor:
    def __init__(self, port: str) -> None:
        self._port = port
        self._serial = None

    def connect(self) -> None:
        try:
            import serial
        except ImportError as exc:
            raise RuntimeError("pyserial is required") from exc
        self._serial = serial.Serial(self._port, baudrate=9600, timeout=1)

    def read_amount(self) -> float:
        if not self._serial:
            raise RuntimeError("Cash acceptor not connected")
        # Placeholder: parse UART protocol from acceptor.
        return 0.0
