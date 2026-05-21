from __future__ import annotations


class LedController:
    def __init__(self, red_pin: int, green_pin: int, blue_pin: int) -> None:
        self._red_pin = red_pin
        self._green_pin = green_pin
        self._blue_pin = blue_pin
        self._gpio = None

    def connect(self) -> None:
        try:
            import RPi.GPIO as GPIO
        except ImportError as exc:
            raise RuntimeError("RPi.GPIO is required on Raspberry Pi") from exc
        self._gpio = GPIO
        self._gpio.setmode(GPIO.BCM)
        for pin in (self._red_pin, self._green_pin, self._blue_pin):
            self._gpio.setup(pin, GPIO.OUT)

    def set_color(self, r: bool, g: bool, b: bool) -> None:
        if not self._gpio:
            raise RuntimeError("LED controller not connected")
        self._gpio.output(self._red_pin, r)
        self._gpio.output(self._green_pin, g)
        self._gpio.output(self._blue_pin, b)
