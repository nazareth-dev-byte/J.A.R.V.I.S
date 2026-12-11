import asyncio
from datetime import datetime
from pathlib import Path

from PIL import ImageGrab

from config.settings import settings
from skills.registry import skill


def _capture() -> str:
    folder = Path(settings.screenshots_dir)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"screenshot_{datetime.now():%Y%m%d_%H%M%S}.png"
    ImageGrab.grab(all_screens=True).save(path)
    return f"Screenshot saved as {path.name} in the {folder.name} folder."


@skill(
    "take_screenshot",
    "Take a screenshot of all screens and save it to the Pictures folder.",
    {"type": "object", "properties": {}},
)
async def take_screenshot() -> str:
    return await asyncio.to_thread(_capture)