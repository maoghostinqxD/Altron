"""Нормализация русской речи и разбор чисел/времени."""

from __future__ import annotations

import re

_UNITS = {
    "ноль": 0, "нуль": 0, "один": 1, "одна": 1, "два": 2, "две": 2,
    "три": 3, "четыре": 4, "пять": 5, "шесть": 6, "семь": 7, "восемь": 8,
    "девять": 9, "десять": 10, "одиннадцать": 11, "двенадцать": 12,
    "тринадцать": 13, "четырнадцать": 14, "пятнадцать": 15,
    "шестнадцать": 16, "семнадцать": 17, "восемнадцать": 18,
    "девятнадцать": 19, "двадцать": 20, "тридцать": 30,
    "сорок": 40, "пятьдесят": 50, "шестьдесят": 60,
}
_TENS = {"двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50, "шестьдесят": 60}


def normalize(text: str) -> str:
    """Нижний регистр, ё → е, без знаков препинания, пробелы схлопнуты."""
    s = text.lower().replace("ё", "е")
    s = re.sub(r"[^a-zа-я0-9:]+", " ", s)
    return " ".join(s.split())


def strip_wake(text: str, wake_words: list[str]) -> str:
    """Убрать триггер в начале фразы: «альтрон время» → «время»."""
    tokens = normalize(text).split()
    wakes = {normalize(w) for w in wake_words}
    while tokens and tokens[0] in wakes:
        tokens.pop(0)
    return " ".join(tokens)


def parse_number(text: str) -> int | None:
    """Цифра или русское число («двадцать пять»)."""
    s = normalize(text)
    if not s:
        return None
    if "полчаса" in s:
        return 30
    digits = re.search(r"\d+", s)
    if digits:
        return int(digits.group())
    words = s.split()
    total = 0
    used = False
    for word in words:
        if word in _TENS:
            total += _TENS[word]
            used = True
        elif word in _UNITS and word not in _TENS:
            total += _UNITS[word]
            used = True
    return total if used else None


def plural_ru(count: int, one: str, few: str, many: str) -> str:
    """«1 минуту», «2 минуты», «5 минут»."""
    n = abs(count) % 100
    if 11 <= n <= 14:
        return many
    last = n % 10
    if last == 1:
        return one
    if 2 <= last <= 4:
        return few
    return many


def parse_clock(text: str) -> tuple[int, int] | None:
    """«7:30», «семь тридцать», «в семь часов» → (7, 30)."""
    s = normalize(text)
    m = re.search(r"(\d{1,2})\s*[:.]\s*(\d{2})", s)
    if m:
        hour, minute = int(m.group(1)), int(m.group(2))
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return hour, minute
    def value(w: str) -> int | None:
        if w.isdigit():
            return int(w)
        return _UNITS.get(w)

    # Слова вроде «будильник», «разбуди», «на» игнорируем — берём только числа.
    words = [w for w in s.split() if value(w) is not None]
    if not words:
        return None
    first = value(words[0])
    if first is None or first > 23:
        return None
    second = value(words[1]) if len(words) > 1 else 0
    if second is None or second > 59:
        second = 0
    return first, second
