"""Время, дата и день недели — всё из локальных часов системы."""

from __future__ import annotations

from datetime import datetime

from ..intents import Intent
from .base import Skill

WEEKDAYS = ("понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье")
MONTHS = (
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
)


class TimeDateSkill(Skill):
    name = "time"

    def handles(self, intent: Intent) -> bool:
        return intent.name in ("time", "date")

    def handle(self, intent: Intent, ctx) -> str:
        now = datetime.now()
        if intent.name == "date":
            weekday = WEEKDAYS[now.weekday()]
            return f"Сегодня {now.day} {MONTHS[now.month - 1]} {now.year} года, {weekday}."
        return f"Сейчас {now:%H:%M}."
