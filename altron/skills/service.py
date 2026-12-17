"""Сервисные команды. Пока без RTC: время можно поправить голосом, без сети."""

from __future__ import annotations

import shutil
import subprocess
from datetime import datetime

from ..intents import Intent
from .base import Skill


class ServiceSkill(Skill):
    name = "service"

    def handles(self, intent: Intent) -> bool:
        return intent.name in ("set_time", "set_time_help")

    def handle(self, intent: Intent, ctx) -> str | None:
        if intent.name == "set_time_help":
            return "Скажите, например: установи время 18:30."
        hour, minute = intent.slots["hour"], intent.slots["minute"]
        now = datetime.now()
        value = f"{now.year:04d}-{now.month:02d}-{now.day:02d} {hour:02d}:{minute:02d}:00"
        attempts = []
        if shutil.which("date"):
            attempts.append(["date", "-s", value])
        if shutil.which("sudo"):
            attempts.append(["sudo", "-n", "/usr/bin/date", "-s", value])
        for cmd in attempts:
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            except (OSError, subprocess.SubprocessError):
                continue
            if result.returncode == 0:
                return f"Время установлено: {hour:02d}:{minute:02d}."
        return "Не удалось установить время: нужны права root."
