import asyncio
from datetime import datetime

import psutil

from skills.registry import skill


def _collect() -> str:
    cpu = psutil.cpu_percent(interval=0.5)
    memory = psutil.virtual_memory().percent
    now = datetime.now().strftime("%A, %d %B %Y, %I:%M %p")
    battery = psutil.sensors_battery()
    if battery is None:
        power = "no battery detected"
    else:
        state = "charging" if battery.power_plugged else "on battery"
        power = f"{battery.percent:.0f} percent, {state}"
    return f"Time: {now}. CPU load: {cpu:.0f} percent. Memory use: {memory:.0f} percent. Battery: {power}."


@skill(
    "system_status",
    "Report the current date and time, CPU load, memory use and battery level of this PC.",
    {"type": "object", "properties": {}},
)
async def system_status() -> str:
    return await asyncio.to_thread(_collect)