"""Заглушки ввода/вывода для разработки на обычном компьютере."""

from __future__ import annotations

from pathlib import Path


class ConsoleMic:
    def __enter__(self) -> "ConsoleMic":
        return self

    def read(self) -> bytes:
        return b""

    def __exit__(self, exc_type, exc, tb) -> None:
        pass


class ConsoleSpeaker:
    def play_wav(self, path: Path) -> None:
        pass

    @staticmethod
    def stop() -> None:
        pass
