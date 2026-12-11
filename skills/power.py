import asyncio
import ctypes

from skills.registry import skill

_DELAY_SECONDS = 3
_pending: set[asyncio.Task] = set()


def _lock() -> None:
    ctypes.windll.user32.LockWorkStation()


def _sleep() -> None:
    ctypes.windll.powrprof.SetSuspendState(False, False, False)


async def _delayed(action) -> None:
    await asyncio.sleep(_DELAY_SECONDS)
    await asyncio.to_thread(action)


@skill(
    "power_control",
    "Lock the PC or put it to sleep.",
    {
        "type": "object",
        "properties": {"action": {"type": "string", "enum": ["lock", "sleep"]}},
        "required": ["action"],
    },
)
async def power_control(action: str) -> str:
    actions = {"lock": _lock, "sleep": _sleep}
    if action not in actions:
        return f"Unsupported power action: {action}"
    task = asyncio.create_task(_delayed(actions[action]))
    _pending.add(task)
    task.add_done_callback(_pending.discard)
    verb = "Locking" if action == "lock" else "Going to sleep"
    return f"{verb} in {_DELAY_SECONDS} seconds."