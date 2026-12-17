"""Таймеры и будильник. Отсчёт идёт по monotonic — скачок часов не сбивает его."""

from __future__ import annotations

import itertools
import threading
from typing import Callable

from ..intents import Intent
from ..text import plural_ru
from .base import Skill

UNIT_FORMS = {
    "секунд": ("секунду", "секунды", "секунд"),
    "минут": ("минуту", "минуты", "минут"),
    "часов": ("час", "часа", "часов"),
}


class TimerRegistry:
    def __init__(self, on_fire: Callable[[str], None]) -> None:
        self._on_fire = on_fire
        self._timers: dict[int, threading.Timer] = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()

    def add(self, seconds: int, label: str) -> None:
        with self._lock:
            timer_id = next(self._ids)
            timer = threading.Timer(max(0.1, seconds), self._fire, args=(timer_id, label))
            timer.daemon = True
            self._timers[timer_id] = timer
        timer.start()

    def _fire(self, timer_id: int, label: str) -> None:
        with self._lock:
            self._timers.pop(timer_id, None)
        self._on_fire(f"Таймер завершён! {label}".strip())

    def cancel_all(self) -> int:
        with self._lock:
            timers = list(self._timers.values())
            self._timers.clear()
        for timer in timers:
            timer.cancel()
        return len(timers)


class TimerSkill(Skill):
    name = "timer"

    def handles(self, intent: Intent) -> bool:
        return intent.name in ("timer_set", "timer_cancel", "timer_help", "alarm_set", "alarm_help")

    def handle(self, intent: Intent, ctx) -> str | None:
        if intent.name == "timer_set":
            seconds = int(intent.slots["seconds"])
            count = int(intent.slots["count"])
            unit = intent.slots["unit"]
            word = plural_ru(count, *UNIT_FORMS[unit])
            ctx.timers.add(seconds, f"Прошло {count} {word}.")
            return f"Таймер на {count} {word} запущен."
        if intent.name == "timer_cancel":
            count = ctx.timers.cancel_all()
            return "Все таймеры отменены." if count else "Активных таймеров нет."
        if intent.name == "timer_help":
            return "Скажите, например: поставь таймер на пять минут."
        if intent.name == "alarm_set":
            hour, minute = intent.slots["hour"], intent.slots["minute"]
            seconds = self._seconds_until(hour, minute)
            ctx.timers.add(seconds, f"Будильник на {hour:02d}:{minute:02d}.")
            return f"Будильник установлен на {hour:02d}:{minute:02d}."
        if intent.name == "alarm_help":
            return "Скажите, например: разбуди в семь тридцать."
        return None

    @staticmethod
    def _seconds_until(hour: int, minute: int) -> int:
        from datetime import datetime, timedelta

        now = datetime.now()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        return int((target - now).total_seconds())
