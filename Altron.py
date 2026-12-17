"""Точка входа: python Altron.py [--dev] [--check-audio] [--config PATH]"""

from __future__ import annotations

import argparse

from altron import __version__
from altron.brain import Assistant
from altron.config import Config


def main() -> None:
    parser = argparse.ArgumentParser(description="Altron — локальный голосовой помощник")
    parser.add_argument("--dev", action="store_true", help="режим разработки: ввод с клавиатуры вместо микрофона")
    parser.add_argument("--config", default=None, help="путь к config.json")
    parser.add_argument("--check-audio", action="store_true", help="показать аудиоустройства и выйти")
    parser.add_argument("--version", action="version", version=f"Altron {__version__}")
    args = parser.parse_args()

    if args.check_audio:
        try:
            from altron.audio import list_devices

            list_devices()
        except Exception as exc:
            print(f"Не удалось получить список устройств: {exc}")
        return

    config = Config.load(args.config)
    Assistant(config, dev=args.dev).run()


if __name__ == "__main__":
    main()
