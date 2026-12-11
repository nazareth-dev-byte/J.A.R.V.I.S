import logging
from typing import Any

from skills.base import Skill, SkillHandler

log = logging.getLogger(__name__)

_SKILLS: dict[str, Skill] = {}


def skill(name: str, description: str, parameters: dict[str, Any]):
    def decorator(handler: SkillHandler) -> SkillHandler:
        _SKILLS[name] = Skill(name, description, parameters, handler)
        return handler

    return decorator


def specs() -> list[dict[str, Any]]:
    return [s.spec() for s in _SKILLS.values()]


async def execute(name: str, arguments: dict[str, Any]) -> str:
    target = _SKILLS.get(name)
    if target is None:
        return f"Unknown skill: {name}"
    try:
        return await target.handler(**arguments)
    except Exception as exc:
        log.exception("Skill %s failed", name)
        return f"Skill {name} failed: {exc}"