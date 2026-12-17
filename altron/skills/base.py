"""Базовый класс навыка."""

from __future__ import annotations

from ..intents import Intent


class Skill:
    name = ""

    def handles(self, intent: Intent) -> bool:
        return intent.name == self.name

    def handle(self, intent: Intent, ctx) -> str | None:
        """Вернуть фразу для озвучки или None, если говорить не нужно."""
        raise NotImplementedError
