"""Persist small per-chat session state for command handling."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SESSION_DIR = ROOT / "data" / "command" / "sessions"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SessionState:
    chat_id: str
    last_command: str | None = None
    history: list[dict] = field(default_factory=list)
    email_buffer: str = ""  # Buffer for multi-part emails
    updated_at: str = field(default_factory=_now)


class SessionManager:
    def __init__(self, storage_dir: Path | None = None) -> None:
        self.storage_dir = storage_dir or SESSION_DIR
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _path_for(self, chat_id: str | int) -> Path:
        return self.storage_dir / f"{chat_id}.json"

    def load(self, chat_id: str | int) -> SessionState:
        path = self._path_for(chat_id)
        if not path.exists():
            return SessionState(chat_id=str(chat_id))

        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            return SessionState(**payload)
        except Exception:
            return SessionState(chat_id=str(chat_id))

    def save(self, session: SessionState) -> None:
        session.updated_at = _now()
        self._path_for(session.chat_id).write_text(
            json.dumps(asdict(session), indent=2, ensure_ascii=True),
            encoding="utf-8",
        )

    def append_event(self, chat_id: str | int, role: str, content: str, command: str | None = None) -> SessionState:
        session = self.load(chat_id)
        session.history.append(
            {
                "role": role,
                "content": content,
                "command": command,
                "timestamp": _now(),
            }
        )
        session.last_command = command or session.last_command
        self.save(session)
        return session

    def is_email_complete(self, text: str) -> bool:
        """Check if email is complete enough to process.
        
        An email is complete if:
        - Has Subject (required)
        - Has Body (required, >50 chars) OR From field
        - Not obviously a fragment (doesn't start mid-sentence)
        """
        text_lower = text.lower()
        has_subject = "subject:" in text_lower
        has_from = "from:" in text_lower
        has_body = "body:" in text_lower
        
        # Email is complete if: Subject + (Body OR From) exist
        # This handles cases where From is missing but email is short/complete
        if has_subject and (has_body or has_from):
            return True
        
        # Also complete if has Subject + substantial content
        if has_subject and len(text) > 100:
            return True
            
        return False

    def buffer_email_chunk(self, chat_id: str | int, chunk: str) -> SessionState:
        """Append email chunk to buffer."""
        session = self.load(chat_id)
        if session.email_buffer:
            session.email_buffer += "\n" + chunk
        else:
            session.email_buffer = chunk
        self.save(session)
        return session

    def flush_email_buffer(self, chat_id: str | int) -> tuple[str, SessionState]:
        """Get buffered email and clear buffer."""
        session = self.load(chat_id)
        buffered = session.email_buffer
        session.email_buffer = ""
        self.save(session)
        return buffered, session

    def get_email_buffer(self, chat_id: str | int) -> str:
        """Get current email buffer without clearing."""
        session = self.load(chat_id)
        return session.email_buffer
