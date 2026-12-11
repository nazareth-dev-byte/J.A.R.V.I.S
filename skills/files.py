import asyncio
import os
import re
from pathlib import Path

from skills.registry import skill

_HOME = Path.home()
_LOCATIONS = {name: _HOME / name.capitalize() for name in ("desktop", "documents", "downloads", "pictures")}
_BLOCKED_SUFFIXES = {
    ".exe", ".bat", ".cmd", ".com", ".msi", ".ps1", ".psm1", ".vbs", ".vbe",
    ".js", ".jse", ".wsf", ".scr", ".lnk", ".reg", ".dll", ".jar", ".hta",
}
_SAFE_NAME = re.compile(r'^[^\\/:*?"<>|\x00-\x1f]{1,120}$')
_SCAN_CAP = 40000

_LOCATION_SCHEMA = {
    "type": "string",
    "enum": list(_LOCATIONS),
    "description": "Which folder to use. Defaults to documents.",
}


def _valid_name(name: str) -> bool:
    return bool(_SAFE_NAME.match(name)) and name.strip(". ") == name


def _search(query: str, roots: list[Path], limit: int) -> list[str]:
    needle = query.lower().strip()
    found: list[str] = []
    scanned = 0
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            for name in [*filenames, *dirnames]:
                scanned += 1
                if needle in name.lower():
                    found.append(os.path.join(dirpath, name))
                if len(found) >= limit or scanned >= _SCAN_CAP:
                    return found
    return found


def _resolve(target: str) -> Path | None:
    candidate = Path(target).expanduser()
    if candidate.is_absolute() and candidate.exists():
        resolved = candidate.resolve()
        return resolved if resolved.is_relative_to(_HOME.resolve()) else None
    matches = _search(target, list(_LOCATIONS.values()), limit=1)
    return Path(matches[0]) if matches else None


def _find(query: str, location: str | None) -> str:
    roots = [_LOCATIONS[location]] if location in _LOCATIONS else list(_LOCATIONS.values())
    matches = _search(query, roots, limit=5)
    if not matches:
        return f"I found nothing matching {query}."
    return "Found: " + "; ".join(Path(m).name + " in " + Path(m).parent.name for m in matches)


def _open(target: str) -> str:
    path = _resolve(target)
    if path is None:
        return f"I could not find {target}."
    if path.suffix.lower() in _BLOCKED_SUFFIXES:
        return "For safety I don't launch program or script files."
    os.startfile(path)
    return f"Opened {path.name}."


def _create_file(name: str, content: str, location: str) -> str:
    if not _valid_name(name):
        return "That file name is not valid."
    folder = _LOCATIONS.get(location, _LOCATIONS["documents"])
    path = folder / name
    if not path.suffix:
        path = path.with_suffix(".txt")
    if path.suffix.lower() in _BLOCKED_SUFFIXES:
        return "For safety I don't create program or script files."
    if path.exists():
        return f"{path.name} already exists, so I did not overwrite it."
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"Created {path.name} in {folder.name}."


def _create_folder(name: str, location: str) -> str:
    if not _valid_name(name):
        return "That folder name is not valid."
    folder = _LOCATIONS.get(location, _LOCATIONS["documents"]) / name
    if folder.exists():
        return f"{name} already exists."
    folder.mkdir(parents=True)
    return f"Created folder {name}."


@skill(
    "find_files",
    "Search the Desktop, Documents, Downloads and Pictures folders for files or folders by name.",
    {
        "type": "object",
        "properties": {"query": {"type": "string"}, "location": _LOCATION_SCHEMA},
        "required": ["query"],
    },
)
async def find_files(query: str, location: str | None = None) -> str:
    return await asyncio.to_thread(_find, query, location)


@skill(
    "open_file",
    "Open a file or folder by name or full path, using its default program.",
    {
        "type": "object",
        "properties": {"name": {"type": "string", "description": "File or folder name, or full path"}},
        "required": ["name"],
    },
)
async def open_file(name: str) -> str:
    return await asyncio.to_thread(_open, name)


@skill(
    "create_file",
    "Create a new text file. Never overwrites an existing file.",
    {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "File name, e.g. notes.txt"},
            "content": {"type": "string", "description": "Text to put in the file"},
            "location": _LOCATION_SCHEMA,
        },
        "required": ["name"],
    },
)
async def create_file(name: str, content: str = "", location: str = "documents") -> str:
    return await asyncio.to_thread(_create_file, name, content, location)


@skill(
    "create_folder",
    "Create a new folder.",
    {
        "type": "object",
        "properties": {"name": {"type": "string"}, "location": _LOCATION_SCHEMA},
        "required": ["name"],
    },
)
async def create_folder(name: str, location: str = "documents") -> str:
    return await asyncio.to_thread(_create_folder, name, location)