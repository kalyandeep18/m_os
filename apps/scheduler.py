"""No-op scheduler for the free tier."""

from __future__ import annotations


class Scheduler:
    def start(self) -> None:
        return None

    def stop(self) -> None:
        return None
