from __future__ import annotations

import time


class Buzzer:
    def __init__(self, pin: int) -> None:
        self._pin = pin
        self._gpio = None

    def connect(self) -> None:
        try:
            import RPi.GPIO as GPIO
        except ImportError as exc:
            raise RuntimeError("RPi.GPIO is required on Raspberry Pi") from exc
        self._gpio = GPIO
        self._gpio.setmode(GPIO.BCM)
        self._gpio.setup(self._pin, GPIO.OUT)

    def beep(self, duration_s: float = 0.2) -> None:
        if not self._gpio:
            raise RuntimeError("Buzzer not connected")
        self._gpio.output(self._pin, True)
        time.sleep(duration_s)
        self._gpio.output(self._pin, False)
