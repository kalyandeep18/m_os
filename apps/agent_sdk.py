"""Thin abstraction for model-backed execution."""

from __future__ import annotations

import os


class AgentSDK:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")

    def available(self) -> bool:
        return bool(self.api_key)

    def generate(self, prompt: str, system_prompt: str = "") -> str | None:
        if not self.available():
            return None
        return None
