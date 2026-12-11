import asyncio
import collections
import logging
import threading
import time

import keyboard
import numpy as np
import sounddevice as sd
import speech_recognition as sr

from config.settings import settings

log = logging.getLogger(__name__)

_SAMPLE_WIDTH = 2
_BLOCK = 1024
_PRE_ROLL_SECONDS = 0.4
_TAIL_SECONDS = 0.3
_TARGET_PEAK = 20000
_MAX_GAIN = 8.0
_SILENCE_PEAK = 50


class SpeechToText:
    def __init__(self) -> None:
        self._recognizer = sr.Recognizer()
        self._stop = threading.Event()

    def close(self) -> None:
        self._stop.set()

    async def listen(self) -> str | None:
        pcm = await asyncio.to_thread(self._record)
        if pcm is None:
            return None
        return await asyncio.to_thread(self._transcribe, pcm)

    def _record(self) -> bytes | None:
        key = settings.ptt_key
        rate = settings.sample_rate
        pre_roll: collections.deque[np.ndarray] = collections.deque(
            maxlen=max(1, int(_PRE_ROLL_SECONDS * rate / _BLOCK))
        )
        recorded: list[np.ndarray] = []
        lock = threading.Lock()
        state = {"recording": False}

        def on_audio(indata, frames, time_info, status) -> None:
            chunk = indata.copy()
            with lock:
                if state["recording"]:
                    recorded.append(chunk)
                else:
                    pre_roll.append(chunk)

        with sd.InputStream(
            samplerate=rate, channels=1, dtype="int16", blocksize=_BLOCK, callback=on_audio
        ):
            while not keyboard.is_pressed(key):
                if self._stop.is_set():
                    return None
                time.sleep(0.01)
            pressed_at = time.monotonic()
            with lock:
                recorded.extend(pre_roll)
                state["recording"] = True
            while keyboard.is_pressed(key) and not self._stop.is_set():
                time.sleep(0.01)
            held = time.monotonic() - pressed_at
            time.sleep(_TAIL_SECONDS)
            with lock:
                state["recording"] = False

        if held < settings.min_record_seconds:
            print("Too short. Hold the key down while you speak.")
            return None
        if not recorded:
            return None

        samples = np.concatenate(recorded)
        peak = int(np.abs(samples.astype(np.int32)).max())
        if peak < _SILENCE_PEAK:
            print("I heard silence. Check your microphone in Windows sound settings.")
            return None
        gain = min(_MAX_GAIN, _TARGET_PEAK / peak)
        boosted = np.clip(samples.astype(np.float32) * gain, -32768, 32767).astype(np.int16)
        return boosted.tobytes()

    def _transcribe(self, pcm: bytes) -> str | None:
        audio = sr.AudioData(pcm, settings.sample_rate, _SAMPLE_WIDTH)
        try:
            return self._recognizer.recognize_google(audio, language=settings.stt_language)
        except sr.UnknownValueError:
            print("Could not understand that. Try again.")
            return None
        except sr.RequestError as exc:
            log.error("Speech service unavailable: %s", exc)
            print("Speech recognition service unreachable. Check your internet connection.")
            return None