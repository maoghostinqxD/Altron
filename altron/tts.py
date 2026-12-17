"""Синтез речи Piper. Модели лежат локально, голос грузится лениво."""

from __future__ import annotations

import tempfile
import uuid
import wave
from pathlib import Path

try:  # piper >= 1.8 переименовал модуль
    from piper_tts import PiperVoice
except ImportError:  # старые версии
    from piper import PiperVoice  # type: ignore[no-redef]


class PiperTTS:
    def __init__(self, config) -> None:
        self.config = config
        self._voices: dict[str, PiperVoice] = {}

    def available_keys(self) -> list[str]:
        return list(self.config.get("models.piper", {}).keys())

    def _voice(self, key: str | None) -> PiperVoice:
        mapping = self.config.get("models.piper", {})
        name = key if key in mapping else "default"
        if name not in mapping:
            raise ValueError("В конфиге нет голоса по умолчанию (models.piper.default)")
        if name not in self._voices:
            path = self.config.model_path(f"piper.{name}")
            if not path.exists():
                raise FileNotFoundError(
                    f"Нет модели голоса: {path}. Запустите install.sh на Raspberry Pi."
                )
            self._voices[name] = PiperVoice.load(str(path))
        return self._voices[name]

    def synthesize(self, text: str, voice_key: str | None = None) -> Path:
        path = Path(tempfile.gettempdir()) / f"altron-{uuid.uuid4().hex}.wav"
        with wave.open(str(path), "wb") as wav:
            self._voice(voice_key).synthesize_wav(text, wav)
        return path


class ConsoleTTS:
    """Dev-режим: печать вместо синтеза."""

    def synthesize(self, text: str, voice_key: str | None = None) -> Path | None:
        print(f"[{voice_key or 'default'}] {text}", flush=True)
        return None
