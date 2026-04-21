"""Load lightweight context for command execution."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONTEXT_DIR = ROOT / "context"


def load_competitors() -> list[str]:
    competitor_file = CONTEXT_DIR / "competitors.md"
    if not competitor_file.exists():
        return []

    return [
        line.strip()
        for line in competitor_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def load_context() -> dict:
    return {
        "competitors": load_competitors(),
        "context_dir": str(CONTEXT_DIR),
    }
