"""Машина состояний: тихое ожидание триггера → прослушка команды → ответ."""

from __future__ import annotations

from dataclasses import dataclass, field

from .config import Config
from .indicators import Indicator
from .intents import parse
from .skills import ALL, TimerRegistry
from .voice import Voice
from .volume import Volume


@dataclass
class Context:
    config: Config
    voice: Voice
    timers: TimerRegistry
    volume: Volume
    state: dict = field(default_factory=dict)


class Assistant:
    def __init__(self, config: Config, dev: bool = False) -> None:
        self.config = config
        self.state: dict = {}
        if dev:
            from .devio import ConsoleMic, ConsoleSpeaker
            from .stt import ConsoleRecognizer
            from .tts import ConsoleTTS

            self.mic = ConsoleMic()
            self.speaker = ConsoleSpeaker()
            self.recognizer = ConsoleRecognizer(config)
            self.tts = ConsoleTTS()
        else:
            from .audio import Microphone, Speaker
            from .stt import VoskRecognizer
            from .tts import PiperTTS

            self.mic = Microphone(config)
            self.speaker = Speaker(config)
            self.recognizer = VoskRecognizer(config)
            self.tts = PiperTTS(config)

        self.voice = Voice(self.tts, self.speaker)
        self.volume = Volume(config)
        self.timers = TimerRegistry(on_fire=lambda text: self.voice.say(text))
        self.indicator = Indicator(config)
        self.ctx = Context(config, self.voice, self.timers, self.volume, self.state)

    def _voice_key(self, trigger: str) -> str:
        available = self.tts.available_keys() if hasattr(self.tts, "available_keys") else []
        return trigger if trigger in available else "default"

    def dispatch(self, intent) -> str | None:
        for skill_cls in ALL:
            skill = skill_cls()
            if skill.handles(intent):
                try:
                    return skill.handle(intent, self.ctx)
                except Exception as exc:
                    print(f"[altron] Ошибка навыка: {exc}", flush=True)
                    return self.config.get("voice.error_reply", "Ошибка.")
        return None

    def run(self) -> None:
        print("[altron] Слушаю. Триггеры: " + ", ".join(self.config.wake_words), flush=True)
        try:
            with self.mic:
                while True:
                    try:
                        trigger = self.recognizer.wait_for_wake(self.mic)
                    except (KeyboardInterrupt, EOFError):
                        break
                    self.indicator.listening(True)
                    key = self._voice_key(trigger)
                    try:
                        text = self.recognizer.listen_command(self.mic)
                    except (KeyboardInterrupt, EOFError):
                        break

                    intent = parse(text, self.config.wake_words)
                    if intent:
                        reply = self.dispatch(intent)
                        if reply:
                            self.state["last_answer"] = reply
                            self.state["voice_key"] = key
                            self.voice.say(reply, key)
                    elif text.strip():
                        self.voice.say(self.config.get("voice.unknown_reply", "Не понял."), key)

                    self.indicator.listening(False)
        finally:
            self.close()
            print("[altron] Остановлен.", flush=True)

    def close(self) -> None:
        self.timers.cancel_all()
        self.voice.wait()
        self.voice.stop()
        self.indicator.close()
