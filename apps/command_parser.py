"""Parse direct commands and infer command intent from plain text."""

from __future__ import annotations

import re
from dataclasses import dataclass


COMMAND_ALIASES = {
    "email": "email",
    "research": "research",
    "document-reviewer": "document-reviewer",
    "documentreviewer": "document-reviewer",
    "review": "document-reviewer",
    "done": "email-complete",
}


@dataclass(frozen=True)
class ParsedCommand:
    """Normalized command metadata."""

    name: str | None
    arguments: str
    raw_text: str
    source: str = "text"


def normalize_command_name(command_name: str) -> str | None:
    return COMMAND_ALIASES.get(command_name.lstrip("/").lower())


def parse_command(text: str) -> ParsedCommand:
    cleaned_text = (text or "").strip()
    if not cleaned_text:
        return ParsedCommand(name=None, arguments="", raw_text="")

    match = re.match(r"^/([A-Za-z0-9_-]+)(?:\s+(.*))?$", cleaned_text, re.DOTALL)
    if not match:
        return ParsedCommand(name=None, arguments=cleaned_text, raw_text=cleaned_text)

    name = normalize_command_name(match.group(1))
    arguments = (match.group(2) or "").strip()
    return ParsedCommand(name=name, arguments=arguments, raw_text=cleaned_text, source="command")


def infer_command(text: str) -> str | None:
    cleaned_text = (text or "").strip().lower()
    if not cleaned_text:
        return None

    if cleaned_text.startswith("/"):
        return parse_command(cleaned_text).name

    email_markers = ["subject:", "from:", "inbox", "email", "unsubscribe", "invoice", "receipt"]
    research_markers = ["competitor", "competitors", "pricing", "positioning", "market", "notion", "slack", "clickup"]
    document_markers = ["contract", "nda", "agreement", "policy", "terms", "privacy", "employment", "offer letter"]

    if any(marker in cleaned_text for marker in email_markers):
        return "email"
    if any(marker in cleaned_text for marker in research_markers):
        return "research"
    if any(marker in cleaned_text for marker in document_markers):
        return "document-reviewer"
    return None
