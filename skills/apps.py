import asyncio
import re
import subprocess

from skills.registry import skill

APP_ALIASES = {
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "edge": "msedge.exe",
    "firefox": "firefox.exe",
    "vscode": "code",
    "vs code": "code",
    "visual studio code": "code",
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "spotify": "spotify.exe",
    "word": "winword.exe",
    "excel": "excel.exe",
    "task manager": "taskmgr.exe",
}

_SAFE_NAME = re.compile(r"^[\w .\-]{1,60}$")

_PARAMS = {
    "type": "object",
    "properties": {"name": {"type": "string", "description": "Application name, e.g. chrome, vscode, notepad"}},
    "required": ["name"],
}


def _resolve(name: str) -> str | None:
    target = APP_ALIASES.get(name.strip().lower(), name.strip().lower())
    return target if _SAFE_NAME.match(target) else None


def _run(command: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(command, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)


@skill("open_application", "Open an application on the PC by name.", _PARAMS)
async def open_application(name: str) -> str:
    target = _resolve(name)
    if target is None:
        return f"Invalid application name: {name}"
    result = await asyncio.to_thread(_run, ["cmd", "/c", "start", "", target])
    return f"Opened {name}." if result.returncode == 0 else f"Could not find an application called {name}."


@skill("close_application", "Close a running application on the PC by name.", _PARAMS)
async def close_application(name: str) -> str:
    target = _resolve(name)
    if target is None:
        return f"Invalid application name: {name}"
    image = target if target.lower().endswith(".exe") else f"{target}.exe"
    result = await asyncio.to_thread(_run, ["taskkill", "/IM", image])
    if result.returncode == 0:
        return f"Closed {name}."
    return f"{name} does not appear to be running."