import asyncio

import keyboard

from skills.registry import skill

_STEP_PERCENT = 2
_TOTAL_STEPS = 50


def _press(key: str, times: int) -> None:
    for _ in range(times):
        keyboard.send(key)


def _apply(action: str, amount: int | None) -> str:
    if action == "mute":
        keyboard.send("volume mute")
        return "Toggled mute."
    if action == "set":
        if amount is None:
            return "I need a volume level between 0 and 100."
        level = max(0, min(100, int(amount)))
        _press("volume down", _TOTAL_STEPS)
        _press("volume up", round(level / _STEP_PERCENT))
        return f"Volume set to about {level} percent."
    change = max(2, min(100, int(amount if amount is not None else 10)))
    _press("volume up" if action == "up" else "volume down", round(change / _STEP_PERCENT))
    return f"Volume turned {action} by about {change} percent."


@skill(
    "volume_control",
    "Change the PC volume. Actions: set (exact level), up, down, mute (this toggles mute on or off).",
    {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["set", "up", "down", "mute"]},
            "amount": {
                "type": "integer",
                "description": "Percent. The target level for set, or the change for up and down (default 10).",
            },
        },
        "required": ["action"],
    },
)
async def volume_control(action: str, amount: int | None = None) -> str:
    return await asyncio.to_thread(_apply, action, amount)