from types import SimpleNamespace

from altron.config import Config
from altron.intents import parse
from altron.skills import ControlSkill, ServiceSkill, TimeDateSkill, TimerRegistry, TimerSkill

WAKES = ["альтрон", "пятница"]


class FakeVoice:
    def __init__(self):
        self.spoken = []
        self.stopped = False

    def say(self, text, key=None):
        self.spoken.append((text, key))

    def stop(self):
        self.stopped = True


class FakeVolume:
    def __init__(self):
        self.value = 90
        self.last_nonzero = 90

    def set(self, value):
        self.value = int(value)
        return self.value

    def step_up(self):
        return self.set(self.value + 15)

    def step_down(self):
        return self.set(self.value - 15)


class FakeTimers:
    def __init__(self):
        self.added = []
        self.cancelled = False

    def add(self, seconds, label):
        self.added.append((seconds, label))

    def cancel_all(self):
        self.cancelled = True
        return len(self.added)


def make_ctx():
    return SimpleNamespace(
        config=Config.load(),
        voice=FakeVoice(),
        timers=FakeTimers(),
        volume=FakeVolume(),
        state={"last_answer": "Сейчас 12:00.", "voice_key": "альтрон"},
    )


def handle(skill, text, ctx):
    return skill.handle(parse(text, WAKES), ctx)


def test_time_and_date():
    ctx = make_ctx()
    skill = TimeDateSkill()
    assert handle(skill, "альтрон время", ctx).startswith("Сейчас ")
    assert handle(skill, "пятница какое число", ctx).startswith("Сегодня ")


def test_timer_and_alarm():
    ctx = make_ctx()
    skill = TimerSkill()
    assert "5 минут" in handle(skill, "таймер на 5 минут", ctx)
    assert ctx.timers.added[0][0] == 300
    handle(skill, "разбуди в 7:30", ctx)
    assert 0 < ctx.timers.added[1][0] <= 24 * 3600
    handle(skill, "отмени таймер", ctx)
    assert ctx.timers.cancelled


def test_volume_and_stop():
    ctx = make_ctx()
    skill = ControlSkill()
    assert "75" in handle(skill, "тише", ctx)
    assert ctx.volume.value == 75
    assert "90" in handle(skill, "громче", ctx)
    assert handle(skill, "выключи звук", ctx) == "Звук выключен."
    assert ctx.volume.value == 0
    handle(skill, "включи звук", ctx)
    assert ctx.volume.value == 90
    assert handle(skill, "стоп", ctx) is None
    assert ctx.voice.stopped


def test_repeat_and_help():
    ctx = make_ctx()
    skill = ControlSkill()
    assert handle(skill, "повтори", ctx) is None
    assert ctx.voice.spoken == [("Сейчас 12:00.", "альтрон")]
    assert "Альтрон" in handle(skill, "что ты умеешь", ctx)


def test_unknown_uses_config_reply(monkeypatch):
    ctx = make_ctx()
    reply = handle(ControlSkill(), "как дела", ctx)
    assert reply == ctx.config.get("voice.unknown_reply")


def test_set_time_without_privileges(monkeypatch):
    ctx = make_ctx()
    monkeypatch.setattr("altron.skills.service.shutil.which", lambda name: None)
    reply = handle(ServiceSkill(), "установи время 18:30", ctx)
    assert "Не удалось" in reply


def test_timer_registry_fires(monkeypatch):
    import threading

    event = threading.Event()
    seen = []
    registry = TimerRegistry(on_fire=lambda text: (seen.append(text), event.set()))
    registry.add(0.1, "тест")
    assert event.wait(2), "таймер не сработал"
    assert seen[0] == "Таймер завершён! тест"
