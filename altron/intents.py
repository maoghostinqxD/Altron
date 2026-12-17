"""Разбор намерений простыми локальными правилами — без LLM и без сети."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .text import normalize, parse_clock, parse_number, strip_wake


@dataclass
class Intent:
    name: str
    slots: dict = field(default_factory=dict)
    raw: str = ""


def _has(text: str, *phrases: str) -> bool:
    padded = f" {text} "
    return any(f" {normalize(p)} " in padded for p in phrases)


def _contains_any(text: str, words: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", text) for w in words)


def parse(text: str, wake_words: list[str] | None = None) -> Intent | None:
    """Пустая фраза → None."""
    phrase = strip_wake(text, wake_words or [])
    if not phrase:
        return None

    raw = normalize(text)
    n = normalize(phrase)

    # 1. Прерывание и управление диалогом
    if _contains_any(n, ("стоп", "остановись", "замолчи", "хватит", "прекрати")):
        return Intent("stop", raw=raw)
    if _has(n, "повтори", "еще раз", "ещё раз"):
        return Intent("repeat", raw=raw)
    if _has(n, "что ты умеешь", "что умеешь", "помощь", "команды", "что ты можешь"):
        return Intent("help", raw=raw)

    # 2. Сервисная установка времени (без интернета)
    if _has(n, "установи время", "поставь время", "переведи часы", "часы на"):
        clock = parse_clock(n)
        if clock:
            return Intent("set_time", {"hour": clock[0], "minute": clock[1]}, raw)
        return Intent("set_time_help", raw=raw)

    # 3. Таймеры и будильник
    if _has(n, "отмени таймер", "сбрось таймер", "убери таймер", "отмени будильник"):
        return Intent("timer_cancel", raw=raw)

    if _contains_any(n, ("будильник", "разбуди")):
        clock = parse_clock(n)
        if clock:
            return Intent("alarm_set", {"hour": clock[0], "minute": clock[1]}, raw)
        return Intent("alarm_help", raw=raw)

    if _contains_any(n, ("таймер", "засеки", "напомни")):
        number = parse_number(n)
        if number is not None:
            if _contains_any(n, ("секунд", "секунду", "сек")):
                seconds = number
                unit = "секунд"
            elif _contains_any(n, ("час", "часа", "часов")):
                seconds = number * 3600
                unit = "часов"
            else:
                seconds = number * 60
                unit = "минут"
            return Intent("timer_set", {"seconds": seconds, "unit": unit, "count": number}, raw)
        return Intent("timer_help", raw=raw)

    # 4. Дата и время
    if _contains_any(n, ("дата", "число", "недели", "сегодня", "календарь")):
        return Intent("date", raw=raw)
    if _contains_any(n, ("время", "времени", "час", "часы")):
        return Intent("time", raw=raw)

    # 5. Звук
    if _has(n, "выключи звук", "без звука", "заглуши"):
        return Intent("volume_mute", raw=raw)
    if _has(n, "включи звук", "верни звук", "сними мьют", "сними mute"):
        return Intent("volume_unmute", raw=raw)
    if _has(n, "громче", "увеличь громкость", "прибавь громкость", "прибавь звук"):
        return Intent("volume_up", raw=raw)
    if _has(n, "тише", "уменьши громкость", "убавь громкость", "убавь звук"):
        return Intent("volume_down", raw=raw)

    return Intent("unknown", raw=raw)
