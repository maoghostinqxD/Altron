"""Распознавание речи Vosk: сначала hotword, потом полная фраза команды."""

from __future__ import annotations

import json
import time

from .audio import rms
from .text import normalize


class VoskRecognizer:
    def __init__(self, config) -> None:
        import vosk  # тяжёлый импорт — только на реальном устройстве

        model_path = config.model_path("vosk")
        if not model_path.exists():
            raise FileNotFoundError(
                f"Нет модели Vosk: {model_path}. Запустите install.sh на Raspberry Pi."
            )
        self._vosk = vosk
        self.model = vosk.Model(str(model_path))
        self.sample_rate = int(config.get("sample_rate", 16000))
        self.wakes = [normalize(w) for w in config.wake_words]
        self.grammar = json.dumps(config.wake_words, ensure_ascii=False)
        self.hot = self._new_hot()
        self.timeout = float(config.get("listen.command_timeout_sec", 6.0))
        self.threshold = float(config.get("listen.silence_threshold", 0.012))
        self.silence = float(config.get("listen.silence_duration_sec", 0.7))

    def _new_hot(self):
        return self._vosk.KaldiRecognizer(self.model, self.sample_rate, self.grammar)

    @staticmethod
    def _text(result_json: str) -> str:
        try:
            return normalize(json.loads(result_json).get("text", ""))
        except (ValueError, TypeError):
            return ""

    @staticmethod
    def _partial(result_json: str) -> str:
        try:
            return normalize(json.loads(result_json).get("partial", ""))
        except (ValueError, TypeError):
            return ""

    def _match(self, text: str) -> str | None:
        return next((w for w in self.wakes if w and w in text), None)

    def wait_for_wake(self, mic) -> str:
        while True:
            data = mic.read()
            if self.hot.AcceptWaveform(data):
                found = self._match(self._text(self.hot.Result()))
            else:
                found = self._match(self._partial(self.hot.PartialResult()))
            if found:
                self.hot = self._new_hot()
                return found

    def listen_command(self, mic) -> str:
        recognizer = self._vosk.KaldiRecognizer(self.model, self.sample_rate)
        started = time.monotonic()
        last_voice = started
        text = ""
        while True:
            now = time.monotonic()
            if now - started >= self.timeout:
                break
            data = mic.read()
            if rms(data) > self.threshold:
                last_voice = now
            if recognizer.AcceptWaveform(data):
                chunk = self._text(recognizer.Result())
                if chunk:
                    text = f"{text} {chunk}".strip()
            if text and now - last_voice >= self.silence:
                break
        return text


class ConsoleRecognizer:
    """Dev-режим: ввод с клавиатуры вместо микрофона."""

    def __init__(self, config) -> None:
        self.config = config
        self._pending = ""

    def wait_for_wake(self, mic=None) -> str:
        line = input("Фраза (например: альтрон время; «выход» чтобы закончить): ").strip()
        if line.lower() in ("выход", "exit", "quit"):
            raise KeyboardInterrupt
        self._pending = line
        found = next(
            (normalize(w) for w in self.config.wake_words if normalize(w) in normalize(line)),
            None,
        )
        return found or "default"

    def listen_command(self, mic=None) -> str:
        return self._pending
