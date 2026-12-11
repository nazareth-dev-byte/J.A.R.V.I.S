import asyncio
import logging

from config.settings import settings
from core.llm import ClaudeBackend
from core.loop import JarvisLoop
from core.router import ToolRouter
from skills import load_all
from voice.stt import SpeechToText
from voice.tts import TextToSpeech


async def main() -> None:
    if not settings.anthropic_api_key:
        raise SystemExit("ANTHROPIC_API_KEY is missing. Add it to .env")
    load_all()
    stt = SpeechToText()
    jarvis = JarvisLoop(stt, ToolRouter(ClaudeBackend()), TextToSpeech())
    try:
        await jarvis.run()
    finally:
        stt.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass