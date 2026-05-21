from __future__ import annotations

import time
from typing import Protocol


class Trigger(Protocol):
    def wait_for_trigger(self, timeout_s: float) -> bool:
        ...


class MockTrigger:
    def wait_for_trigger(self, timeout_s: float) -> bool:
        time.sleep(timeout_s)
        return False


class GPIOTrigger:
    def __init__(self, pin: int, active_high: bool = True) -> None:
        self._pin = pin
        self._active_high = active_high
        self._gpio = None

    def connect(self) -> None:
        try:
            import RPi.GPIO as GPIO
        except ImportError as exc:
            raise RuntimeError("RPi.GPIO is required on Raspberry Pi") from exc
        self._gpio = GPIO
        self._gpio.setmode(GPIO.BCM)
        pull = GPIO.PUD_DOWN if self._active_high else GPIO.PUD_UP
        self._gpio.setup(self._pin, GPIO.IN, pull_up_down=pull)

    def wait_for_trigger(self, timeout_s: float) -> bool:
        if not self._gpio:
            raise RuntimeError("Trigger not connected")
        edge = self._gpio.RISING if self._active_high else self._gpio.FALLING
        timeout_ms = int(timeout_s * 1000)
        channel = self._gpio.wait_for_edge(self._pin, edge, timeout=timeout_ms)
        return channel is not None
