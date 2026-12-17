"""Громкость через amixer. На dev-машине команды просто не находятся — это нормально."""

from __future__ import annotations

import shutil
import subprocess


class Volume:
    def __init__(self, config) -> None:
        self.step = int(float(config.get("volume.step", 0.15)) * 100)
        initial = int(config.get("volume.default", 90))
        self.last_nonzero = initial or 90
        self._value = initial

    @property
    def value(self) -> int:
        return self._value

    def set(self, percent: int) -> int:
        value = max(0, min(100, int(percent)))
        if value:
            self.last_nonzero = value
        self._value = value
        if shutil.which("amixer"):
            for control in ("Master", "Headphone", "PCM"):
                try:
                    result = subprocess.run(
                        ["amixer", "-q", "sset", control, f"{value}%"],
                        capture_output=True,
                        timeout=3,
                    )
                except (OSError, subprocess.SubprocessError):
                    return value
                if result.returncode == 0:
                    break
        return value

    def step_up(self) -> int:
        return self.set(self._value + self.step)

    def step_down(self) -> int:
        return self.set(self._value - self.step)
