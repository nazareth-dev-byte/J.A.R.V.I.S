import asyncio
import contextlib
import ctypes
import logging
import os
import subprocess
import tempfile
import time

import edge_tts

from config.settings import settings

log = logging.getLogger(__name__)

_ALIAS = "jarvis_tts"
_ONLINE_TIMEOUT = 12
_RETRY_COOLDOWN = 60
_winmm = ctypes.windll.winmm
_SAPI_SCRIPT = (
    "Add-Type -AssemblyName System.Speech; "
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "$s.Speak($env:JARVIS_TEXT)"
)


def _mci(command: str) -> None:
    error = _winmm.mciSendStringW(command, None, 0, None)
    if error:
        raise RuntimeError(f"MCI error {error} for: {command}")


def _play(path: str) -> None:
    _mci(f'open "{path}" type mpegvideo alias {_ALIAS}')
    try:
        _mci(f"play {_ALIAS} wait")
    finally:
        _winmm.mciSendStringW(f"close {_ALIAS}", None, 0, None)


def _speak_offline(text: str) -> None:
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", _SAPI_SCRIPT],
        env={**os.environ, "JARVIS_TEXT": text},
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=False,
    )


class TextToSpeech:
    def __init__(self) -> None:
        self._retry_online_at = 0.0

    async def speak(self, text: str) -> None:
        if not text.strip():
            return
        path = await self._synthesize(text)
        if path is None:
            await asyncio.to_thread(_speak_offline, text)
            return
        try:
            await asyncio.to_thread(_play, path)
        except Exception:
            log.exception("Speech playback failed")
        finally:
            with contextlib.suppress(OSError):
                os.unlink(path)

    async def _synthesize(self, text: str) -> str | None:
        if time.monotonic() < self._retry_online_at:
            return None
        fd, path = tempfile.mkstemp(suffix=".mp3")
        os.close(fd)
        try:
            await asyncio.wait_for(
                edge_tts.Communicate(text, settings.tts_voice).save(path), _ONLINE_TIMEOUT
            )
            return path
        except Exception as exc:
            log.warning("Online voice unavailable (%s), using offline voice", type(exc).__name__)
            self._retry_online_at = time.monotonic() + _RETRY_COOLDOWN
            with contextlib.suppress(OSError):
                os.unlink(path)
            return None

    def stop(self) -> None:
        _winmm.mciSendStringW(f"stop {_ALIAS}", None, 0, None)