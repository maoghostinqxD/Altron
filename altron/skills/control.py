"""Управление громкостью, пауза и повтор последнего ответа."""

from __future__ import annotations

from ..intents import Intent
from .base import Skill

HELP = (
    "Я умею говорить время и дату, включать таймер и будильник, "
    "менять громкость, повторять последний ответ и отвечать на «стоп». "
    "Начните с триггера: Альтрон или Пятница."
)


class ControlSkill(Skill):
    name = "control"

    def handles(self, intent: Intent) -> bool:
        return intent.name in (
            "volume_up", "volume_down", "volume_mute", "volume_unmute",
            "stop", "repeat", "help", "unknown",
        )

    def handle(self, intent: Intent, ctx) -> str | None:
        name = intent.name
        if name == "volume_up":
            value = ctx.volume.step_up()
            return f"Громкость {int(value)} процентов."
        if name == "volume_down":
            value = ctx.volume.step_down()
            return f"Громкость {int(value)} процентов."
        if name == "volume_mute":
            ctx.volume.set(0)
            return "Звук выключен."
        if name == "volume_unmute":
            ctx.volume.set(ctx.volume.last_nonzero)
            return "Звук включён."
        if name == "stop":
            ctx.voice.stop()
            return None
        if name == "repeat":
            last = ctx.state.get("last_answer")
            if last:
                ctx.voice.say(last, ctx.state.get("voice_key"))
            return None
        if name == "help":
            return HELP
        return ctx.config.get("voice.unknown_reply", "Не понял.")
