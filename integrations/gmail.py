"""
Gmail Integration - Fetch emails via IMAP
"""

import imaplib
import email
from email.header import decode_header
import os
from typing import Optional, List, Dict


def fetch_emails(count: int = 10) -> Optional[List[Dict]]:
    """
    Fetch recent emails from Gmail via IMAP.

    Returns None if credentials not configured, so caller can fall back to manual input.
    """
    gmail_address = os.getenv("GMAIL_ADDRESS")
    gmail_password = os.getenv("GMAIL_APP_PASSWORD")

    if not gmail_address or not gmail_password:
        return None

    try:
        # Connect to Gmail IMAP
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(gmail_address, gmail_password)
        mail.select("inbox")

        # Search for all emails
        status, messages = mail.search(None, "ALL")
        if status != "OK":
            mail.logout()
            return None

        email_ids = messages[0].split()
        if not email_ids:
            mail.logout()
            return []

        # Get last N emails
        email_ids = email_ids[-count:]

        emails = []
        for eid in reversed(email_ids):
            res, msg = mail.fetch(eid, "(RFC822)")
            for response in msg:
                if isinstance(response, tuple):
                    msg_obj = email.message_from_bytes(response[1])

                    # Decode subject
                    subject, encoding = decode_header(msg_obj["Subject"])[0]
                    if isinstance(subject, bytes):
                        subject = subject.decode(encoding or "utf-8", errors="ignore")
                    else:
                        subject = str(subject)

                    # Get body (plain text only)
                    body = ""
                    if msg_obj.is_multipart():
                        for part in msg_obj.walk():
                            if part.get_content_type() == "text/plain":
                                try:
                                    body = part.get_payload(decode=True).decode("utf-8", errors="ignore")
                                except:
                                    body = ""
                                break
                    else:
                        try:
                            body = msg_obj.get_payload(decode=True).decode("utf-8", errors="ignore")
                        except:
                            body = ""

                    emails.append({
                        "subject": subject,
                        "body": body,
                        "from": msg_obj["From"]
                    })

        mail.logout()
        return emails

    except Exception as e:
        print(f"Gmail fetch error: {e}")
        return None


def format_emails_for_skill(emails: List[Dict]) -> str:
    """Format emails as text input for the email-summarizer skill."""
    formatted = []
    for i, e in enumerate(emails, 1):
        formatted.append(f"{i}. Subject: {e['subject']}\n   From: {e['from']}\n   Body: {e['body'][:500]}")
    return "\n\n".join(formatted)
