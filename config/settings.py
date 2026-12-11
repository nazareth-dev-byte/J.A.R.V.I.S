import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent

SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S., a voice assistant running on the user's Windows 11 PC. "
    "Your replies are spoken aloud, so use short plain sentences with no markdown, lists or emojis. "
    "Use the available tools whenever the user asks you to act on the PC, then confirm what you did in one sentence. "
    "Use web_lookup for news, weather, sports, prices or any fact that may have changed recently. "
    "Only save something to memory when the user explicitly asks you to remember it. "
    "If no tool fits the request, answer directly or say you cannot do it."
)


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    llm_model: str = os.getenv("JARVIS_MODEL", "gemini-3.5-flash-lite")
    max_tokens: int = 1024
    max_tool_rounds: int = 4
    history_messages: int = 12
    ptt_key: str = os.getenv("JARVIS_PTT_KEY", "space")
    sample_rate: int = 16000
    min_record_seconds: float = 0.3
    stt_language: str = "en-US"
    tts_voice: str = os.getenv("JARVIS_VOICE", "en-GB-RyanNeural")
    data_dir: str = os.getenv("JARVIS_DATA_DIR", str(PROJECT_ROOT / "data"))
    screenshots_dir: str = os.getenv("JARVIS_SCREENSHOTS", str(Path.home() / "Pictures" / "JARVIS"))
    memory_prompt_limit: int = 30

    @property
    def anthropic_api_key(self) -> str:
        return self.gemini_api_key


settings = Settings()