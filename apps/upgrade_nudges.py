"""Upgrade nudge selection for successful command outputs."""

from __future__ import annotations

from .response_templates import ONBOARDING_MESSAGE


UPGRADE_NUDGES: dict[str, str] = {
    "email": (
        "✨ M' OS Pro gives you automatic inbox summaries, priority flags, and next-step follow-ups.\n\n"
        "Upgrade for a faster founder inbox."
    ),
    "research": (
        "✨ M' OS Pro gives you live competitor tracking, pricing alerts, and market gap detection.\n\n"
        "Upgrade for always-on market visibility."
    ),
    "document-reviewer": (
        "✨ M' OS Pro gives you contract red-flag detection, clause risk checks, and redline guidance.\n\n"
        "Upgrade for instant document review power."
    ),
}

_SUPPRESSED_PREFIXES = ("❌", "⚠️")
_ONBOARDING_PREFIX = "Welcome to M' OS 🚀"
_EMAIL_SUCCESS_HEADER = "## Email Summary"
_RESEARCH_SUCCESS_HEADER = "## 🎯 Competitive Intelligence Report"
_REVIEW_SUCCESS_HEADER = "## Document Review Report"
_REVIEW_EMPTY_PROMPT = "## Document Review Report\n\n### Summary\n- Paste a contract, NDA, employment doc, or investment term sheet."


def build_upgrade_nudge(command_name: str | None, response_text: str | None) -> str | None:
    """Return the post-output upgrade message for qualifying responses."""
    if not should_send_upgrade_nudge(command_name, response_text):
        return None
    return UPGRADE_NUDGES.get(command_name or "")


def should_send_upgrade_nudge(command_name: str | None, response_text: str | None) -> bool:
    """Return True only for successful skill outputs that should get a nudge."""
    cleaned_text = (response_text or "").strip()
    if not cleaned_text:
        return False

    if command_name not in UPGRADE_NUDGES:
        return False

    if cleaned_text.startswith(_SUPPRESSED_PREFIXES):
        return False

    if cleaned_text.startswith(_ONBOARDING_PREFIX):
        return False

    if command_name == "email":
        return _is_successful_email_output(cleaned_text)

    if command_name == "research":
        return _is_successful_research_output(cleaned_text)

    if command_name == "document-reviewer":
        return _is_successful_review_output(cleaned_text)

    return False


def _is_successful_email_output(response_text: str) -> bool:
    if not response_text.startswith(_EMAIL_SUCCESS_HEADER):
        return False
    if "**Total:** 0 emails" in response_text:
        return False
    if "No email content provided." in response_text:
        return False
    return True


def _is_successful_research_output(response_text: str) -> bool:
    if not response_text.startswith(_RESEARCH_SUCCESS_HEADER):
        return False
    if "Insufficient data" in response_text:
        return False
    if "Try more specific competitor names" in response_text:
        return False
    if "check network access" in response_text:
        return False
    return True


def _is_successful_review_output(response_text: str) -> bool:
    if not response_text.startswith(_REVIEW_SUCCESS_HEADER):
        return False
    if response_text.startswith(_REVIEW_EMPTY_PROMPT):
        return False
    return True
