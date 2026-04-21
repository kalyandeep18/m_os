"""Agent registry for the free-tier runtime."""

from __future__ import annotations


class AgentManager:
    def __init__(self) -> None:
        self._agents = {"general-assistant": "general-assistant"}

    def default_agent(self) -> str:
        return "general-assistant"

    def resolve(self, agent_name: str | None) -> str:
        if not agent_name:
            return self.default_agent()
        return self._agents.get(agent_name, self.default_agent())
