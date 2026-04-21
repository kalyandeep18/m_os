from __future__ import annotations

import asyncio
from types import SimpleNamespace

from apps.bot import _unified_handler
from apps.orchestrator import OrchestrationResult
from apps.response_templates import ONBOARDING_MESSAGE
from apps.upgrade_nudges import build_upgrade_nudge, should_send_upgrade_nudge


class _FakeOrchestrator:
    def __init__(self, result: OrchestrationResult) -> None:
        self._result = result

    def handle_text(self, text: str, chat_id: str | int = "anonymous", user_name: str | None = None) -> OrchestrationResult:
        return self._result


def _make_update(text: str = "sample input", update_id: int = 1) -> SimpleNamespace:
    async def _reply_text(text: str, parse_mode: str | None = None) -> None:
        sent_messages.append(text)

    sent_messages: list[str] = []
    message = SimpleNamespace(reply_text=_reply_text, sent_messages=sent_messages, message_id=1, text=text)
    return SimpleNamespace(
        effective_message=message,
        effective_chat=SimpleNamespace(id=12345),
        effective_user=SimpleNamespace(full_name="Founder User"),
        update_id=update_id,
        _sent_messages=sent_messages,
    )


def _make_context(result: OrchestrationResult) -> SimpleNamespace:
    return SimpleNamespace(application=SimpleNamespace(bot_data={"orchestrator": _FakeOrchestrator(result)}))


def test_build_upgrade_nudge_for_successful_commands() -> None:
    assert build_upgrade_nudge("email", "## Email Summary\n\n**Total:** 1 emails | Urgent: 0 | Info: 1 | Low: 0") == (
        "✨ M' OS Pro gives you automatic inbox summaries, priority flags, and next-step follow-ups.\n\n"
        "Upgrade for a faster founder inbox."
    )
    assert build_upgrade_nudge("research", "## 🎯 Competitive Intelligence Report\n\n**Data Freshness:** 2 live sources analyzed") == (
        "✨ M' OS Pro gives you live competitor tracking, pricing alerts, and market gap detection.\n\n"
        "Upgrade for always-on market visibility."
    )
    assert build_upgrade_nudge("document-reviewer", "## Document Review Report\n\n### Summary\n- SERVICES AGREEMENT\n- 🟢 LOW RISK\n- This is a services agreement or SOW, so the main questions are scope, deliverables, payment timing, IP ownership, liability, and how either side can exit.") == (
        "✨ M' OS Pro gives you contract red-flag detection, clause risk checks, and redline guidance.\n\n"
        "Upgrade for instant document review power."
    )


def test_build_upgrade_nudge_suppresses_startup_and_fallbacks() -> None:
    assert build_upgrade_nudge("email", ONBOARDING_MESSAGE) is None
    assert build_upgrade_nudge("email", "## Email Summary\n\n🔵 **INFORMATION** (0)\n- No email content provided.\n\n---\n**Total:** 0 emails | Urgent: 0 | Info: 0 | Low: 0") is None
    assert build_upgrade_nudge("research", "## 🎯 Competitive Intelligence Report\n\n- Insufficient data to analyze specific pricing or recent changes for any competitor.") is None
    assert build_upgrade_nudge("document-reviewer", "## Document Review Report\n\n### Summary\n- Paste a contract, NDA, employment doc, or investment term sheet.\n\n### Key Points\n- I’ll identify the risks and the exact clauses to change.") is None
    assert build_upgrade_nudge("email", "❌ Error: something broke") is None
    assert build_upgrade_nudge(None, "## Email Summary\n\n**Total:** 1 emails | Urgent: 0 | Info: 1 | Low: 0") is None


def test_should_send_upgrade_nudge_matches_supported_commands_only() -> None:
    assert should_send_upgrade_nudge("email", "## Email Summary\n\n**Total:** 1 emails | Urgent: 0 | Info: 1 | Low: 0")
    assert should_send_upgrade_nudge("research", "## 🎯 Competitive Intelligence Report\n\n**Data Freshness:** 1 live sources analyzed")
    assert should_send_upgrade_nudge("document-reviewer", "## Document Review Report\n\n### Summary\n- NDA\n- 🟢 LOW RISK\n- This is an NDA, so the main questions are confidentiality scope, exclusions, duration, and who can receive the information.\n\n### Key Points\n- None identified")
    assert not should_send_upgrade_nudge("done", "## Email Summary\n\n**Total:** 1 emails | Urgent: 0 | Info: 1 | Low: 0")
    assert not should_send_upgrade_nudge("email-complete", "## Email Summary\n\n**Total:** 1 emails | Urgent: 0 | Info: 1 | Low: 0")


def test_unified_handler_sends_nudge_after_successful_email_output() -> None:
    result = OrchestrationResult(
        command_name="email",
        response_text="## Email Summary\n\n🔵 **INFORMATION** (1)\n1. Subject\n   From: Sender\n   Action: Review billing and pay or confirm receipt\n\n---\n**Total:** 1 emails | Urgent: 0 | Info: 1 | Low: 0",
    )
    update = _make_update("/email subject: hello", update_id=101)
    context = _make_context(result)

    asyncio.run(_unified_handler(update, context))

    assert update._sent_messages == [
        result.response_text,
        "✨ M' OS Pro gives you automatic inbox summaries, priority flags, and next-step follow-ups.\n\nUpgrade for a faster founder inbox.",
    ]


def test_unified_handler_suppresses_nudge_for_onboarding_and_fallback() -> None:
    onboarding_result = OrchestrationResult(
        command_name=None,
        response_text=ONBOARDING_MESSAGE,
    )
    update = _make_update("/start", update_id=102)
    context = _make_context(onboarding_result)

    asyncio.run(_unified_handler(update, context))

    assert update._sent_messages == [onboarding_result.response_text]
