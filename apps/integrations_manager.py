"""Integration helpers for command execution."""

from __future__ import annotations

from integrations.gmail import fetch_emails, format_emails_for_skill


class IntegrationsManager:
    def fetch_email_input(self, count: int = 15) -> str | None:
        emails = fetch_emails(count=count)
        if emails is None:
            return None
        if not emails:
            return ""
        return format_emails_for_skill(emails)
