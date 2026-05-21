from __future__ import annotations

import time


class BarrierController:
    def __init__(self, gpio_pin: int) -> None:
        self._gpio_pin = gpio_pin
        self._pi = None

    def connect(self) -> None:
        try:
            import pigpio
        except ImportError as exc:
            raise RuntimeError("pigpio is required on Raspberry Pi") from exc
        self._pi = pigpio.pi()
        if not self._pi.connected:
            raise RuntimeError("pigpio daemon not running")

    def open_for(self, open_us: int, close_us: int, hold_s: float, hz: int = 50) -> None:
        if not self._pi:
            raise RuntimeError("Barrier controller not connected")
        self._pi.set_mode(self._gpio_pin, 1)
        self._pi.set_PWM_frequency(self._gpio_pin, hz)
        self._pi.set_servo_pulsewidth(self._gpio_pin, open_us)
        time.sleep(hold_s)
        self._pi.set_servo_pulsewidth(self._gpio_pin, close_us)

    def close(self) -> None:
        if self._pi:
            self._pi.stop()
            self._pi = None
