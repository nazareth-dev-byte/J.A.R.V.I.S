from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

SkillHandler = Callable[..., Awaitable[str]]


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: SkillHandler

    def spec(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }