"""Одна очередь речи на всех: ответы ассистента и сообщения таймеров не режут друг друга."""

from __future__ import annotations

import queue
import threading


class Voice:
    def __init__(self, tts, speaker) -> None:
        self._tts = tts
        self._speaker = speaker
        self._queue: queue.Queue[tuple[int, str, str | None]] = queue.Queue()
        self._generation = 0
        self._lock = threading.Lock()
        threading.Thread(target=self._run, name="altron-voice", daemon=True).start()

    def say(self, text: str, voice_key: str | None = None) -> None:
        if not text:
            return
        with self._lock:
            generation = self._generation
        self._queue.put((generation, text, voice_key))

    def stop(self) -> None:
        """Сбросить очередь и остановить текущее воспроизведение."""
        with self._lock:
            self._generation += 1
        while True:
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                break
        stopper = getattr(self._speaker, "stop", None)
        if stopper:
            try:
                stopper()
            except Exception:
                pass

    def wait(self, timeout: float | None = None) -> None:
        self._queue.join()

    def _run(self) -> None:
        while True:
            generation, text, key = self._queue.get()
            wav = None
            try:
                with self._lock:
                    current = self._generation
                if generation != current:
                    continue
                wav = self._tts.synthesize(text, key)
                with self._lock:
                    current = self._generation
                if generation != current:
                    continue
                if wav is not None:
                    self._speaker.play_wav(wav)
            except Exception as exc:
                print(f"[altron] Ошибка синтеза/воспроизведения: {exc}", flush=True)
            finally:
                if wav is not None:
                    try:
                        wav.unlink(missing_ok=True)
                    except OSError:
                        pass
                self._queue.task_done()
