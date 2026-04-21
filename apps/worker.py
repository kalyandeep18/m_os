"""High-level worker for command execution."""

from __future__ import annotations

from .skill_router import SkillRouter


class FounderAssistantWorker:
    def __init__(self, skill_router: SkillRouter | None = None) -> None:
        self.skill_router = skill_router or SkillRouter()

    def run(self, command_name: str | None, text: str, context: dict | None = None) -> str:
        return self.skill_router.route(command_name, text, context=context)
