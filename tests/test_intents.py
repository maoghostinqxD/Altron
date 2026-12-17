import pytest

from altron.intents import parse
from altron.text import normalize, parse_clock, parse_number, strip_wake

WAKES = ["альтрон", "пятница"]


@pytest.mark.parametrize(
    "text,name",
    [
        ("альтрон время", "time"),
        ("Пятница, который час?", "time"),
        ("альтрон сколько времени", "time"),
        ("пятница, какое сегодня число?", "date"),
        ("альтрон день недели", "date"),
        ("стоп", "stop"),
        ("замолчи", "stop"),
        ("повтори", "repeat"),
        ("что ты умеешь", "help"),
        ("тише", "volume_down"),
        ("уменьши громкость", "volume_down"),
        ("громче", "volume_up"),
        ("выключи звук", "volume_mute"),
        ("включи звук", "volume_unmute"),
        ("как дела", "unknown"),
    ],
)
def test_simple_intents(text, name):
    intent = parse(text, WAKES)
    assert intent is not None
    assert intent.name == name


def test_timer_minutes():
    intent = parse("альтрон, поставь таймер на 5 минут", WAKES)
    assert intent.name == "timer_set"
    assert intent.slots["seconds"] == 300


def test_timer_seconds():
    intent = parse("засеки 30 секунд", WAKES)
    assert intent.name == "timer_set"
    assert intent.slots["seconds"] == 30


def test_timer_half_hour_words():
    intent = parse("напомни через полчаса", WAKES)
    assert intent.name == "timer_set"
    assert intent.slots["seconds"] == 1800


def test_timer_hours():
    intent = parse("таймер на 2 часа", WAKES)
    assert intent.slots["seconds"] == 7200


def test_alarm_digits():
    intent = parse("альтрон разбуди в 7:30", WAKES)
    assert intent.name == "alarm_set"
    assert (intent.slots["hour"], intent.slots["minute"]) == (7, 30)


def test_alarm_words():
    intent = parse("пятница будильник на семь тридцать", WAKES)
    assert intent.name == "alarm_set"
    assert (intent.slots["hour"], intent.slots["minute"]) == (7, 30)


def test_set_time():
    intent = parse("установи время 18:45", WAKES)
    assert intent.name == "set_time"
    assert (intent.slots["hour"], intent.slots["minute"]) == (18, 45)


def test_timer_cancel():
    assert parse("альтрон отмени таймер", WAKES).name == "timer_cancel"


def test_empty_after_wake():
    assert parse("альтрон", WAKES) is None
    assert parse("", WAKES) is None


def test_text_helpers():
    assert normalize("Ёлочка, привет!") == "елочка привет"
    assert strip_wake("Пятница, время!", WAKES) == "время"
    assert parse_number("двадцать пять") == 25
    assert parse_clock("в 9:05") == (9, 5)
