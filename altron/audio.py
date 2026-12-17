"""Звук: USB-микрофон и наушники. На Raspberry Pi — через ALSA/PulseAudio."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import sounddevice as sd


def list_devices() -> None:
    print("Доступные аудиоустройства (индексы для config.json → devices):")
    for index, device in enumerate(sd.query_devices()):
        print(f"  [{index}] {device['name']}  in={device['max_input_channels']} out={device['max_output_channels']}")


class Microphone:
    def __init__(self, config) -> None:
        self.samplerate = int(config.get("sample_rate", 16000))
        self.blocksize = int(config.get("blocksize", 8000))
        self.device = config.get("devices.microphone")
        self._stream: sd.RawInputStream | None = None

    def __enter__(self) -> "Microphone":
        self._stream = sd.RawInputStream(
            samplerate=self.samplerate,
            blocksize=self.blocksize,
            device=self.device,
            channels=1,
            dtype="int16",
        )
        return self

    def read(self) -> bytes:
        assert self._stream is not None
        data, _overflowed = self._stream.read(self.blocksize)
        return bytes(data)

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._stream is not None:
            self._stream.close()
            self._stream = None


class Speaker:
    def __init__(self, config) -> None:
        self.device = config.get("devices.speaker")

    def play_wav(self, path: Path) -> None:
        with wave.open(str(path), "rb") as wav:
            if wav.getsampwidth() != 2:
                raise ValueError("Ожидается 16-битный PCM WAV")
            rate = wav.getframerate()
            channels = wav.getnchannels()
            frames = wav.readframes(wav.getnframes())
        samples = np.frombuffer(frames, dtype="<i2").reshape(-1, channels)
        sd.play(samples, rate, device=self.device, blocking=True)

    @staticmethod
    def stop() -> None:
        sd.stop()


def rms(data: bytes) -> float:
    """Уровень громкости фрагмента 0..1."""
    if not data:
        return 0.0
    samples = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0
    return float(np.sqrt(np.mean(samples * samples)))
