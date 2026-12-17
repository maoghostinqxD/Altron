"""Опциональный GPIO-индикатор. По умолчанию выключен: пока плата «голая»."""

from __future__ import annotations


class Indicator:
    def __init__(self, config) -> None:
        self._led = None
        if not config.get("gpio.enabled", False):
            return
        try:
            from gpiozero import LED

            self._led = LED(int(config.get("gpio.led_pin", 17)))
        except Exception as exc:  # нет gpiozero / не Raspberry Pi
            print(f"[altron] GPIO-индикатор недоступен: {exc}", flush=True)

    def listening(self, on: bool) -> None:
        if self._led is None:
            return
        if on:
            self._led.on()
        else:
            self._led.off()

    def close(self) -> None:
        if self._led is not None:
            self._led.close()
