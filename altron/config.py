"""Загрузка конфигурации. Файл лежит рядом с проектом, всё внутри — локально."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

DEFAULT: dict[str, Any] = {
    "sample_rate": 16000,
    "blocksize": 8000,
    "devices": {"microphone": None, "speaker": None},
    "wake_words": ["альтрон", "пятница"],
    "models": {
        "vosk": "models/vosk-model-small-ru-0.22",
        "piper": {
            "альтрон": "models/ru_RU-ruslan-medium.onnx",
            "пятница": "models/ru_RU-irina-medium.onnx",
            "default": "models/ru_RU-ruslan-medium.onnx",
        },
    },
    "listen": {
        "command_timeout_sec": 6.0,
        "silence_threshold": 0.012,
        "silence_duration_sec": 0.7,
    },
    "voice": {
        "acknowledge": False,
        "unknown_reply": "Не понял. Скажите «что ты умеешь».",
        "error_reply": "Ошибка при выполнении команды.",
    },
    "volume": {"step": 0.15, "default": 90},
    "gpio": {"enabled": False, "led_pin": 17, "mute_button_pin": 27},
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class Config:
    def __init__(self, data: dict[str, Any], path: Path | None = None) -> None:
        self.data = data
        self.path = path

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Config":
        file = Path(path) if path is not None else ROOT / "config.json"
        if file.exists():
            user = json.loads(file.read_text(encoding="utf-8"))
        else:
            user = {}
        return cls(_deep_merge(DEFAULT, user), file)

    def get(self, dotted: str, default: Any = None) -> Any:
        node: Any = self.data
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    @property
    def wake_words(self) -> list[str]:
        return list(self.get("wake_words", []))

    def model_path(self, name: str) -> Path:
        rel = self.get(f"models.{name}")
        if not rel:
            raise ValueError(f"В конфиге нет пути к модели «{name}»")
        path = Path(rel)
        return path if path.is_absolute() else ROOT / path
