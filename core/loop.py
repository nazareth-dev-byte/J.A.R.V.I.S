import logging

from config.settings import settings
from core.router import ToolRouter
from voice.stt import SpeechToText
from voice.tts import TextToSpeech

log = logging.getLogger(__name__)

_EXIT_PHRASES = {"exit", "quit", "shut down", "shutdown", "goodbye", "go to sleep jarvis"}


class JarvisLoop:
    def __init__(self, stt: SpeechToText, router: ToolRouter, tts: TextToSpeech) -> None:
        self._stt = stt
        self._router = router
        self._tts = tts

    async def run(self) -> None:
        await self._tts.speak("Online and ready.")
        while True:
            print(f"[hold {settings.ptt_key.upper()} to talk]")
            text = await self._stt.listen()
            if not text:
                continue
            print(f"You: {text}")
            if text.lower().strip() in _EXIT_PHRASES:
                await self._tts.speak("Shutting down.")
                return
            try:
                reply = await self._router.handle(text)
            except Exception:
                log.exception("Turn failed")
                reply = "Something went wrong while processing that."
            print(f"JARVIS: {reply}")
            await self._tts.speak(reply)