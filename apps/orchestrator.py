"""Core command orchestration."""

from __future__ import annotations

from dataclasses import dataclass

from .agent_manager import AgentManager
from .command_parser import infer_command, parse_command
from .integrations_manager import IntegrationsManager
from .memory_loader import load_context
from .session_manager import SessionManager
from .skill_router import SkillRouter
from .worker import FounderAssistantWorker


@dataclass(frozen=True)
class OrchestrationResult:
    command_name: str | None
    response_text: str


class CommandOrchestrator:
    def __init__(
        self,
        session_manager: SessionManager | None = None,
        integrations_manager: IntegrationsManager | None = None,
        agent_manager: AgentManager | None = None,
        worker: FounderAssistantWorker | None = None,
    ) -> None:
        self.session_manager = session_manager or SessionManager()
        self.integrations_manager = integrations_manager or IntegrationsManager()
        self.agent_manager = agent_manager or AgentManager()
        self.worker = worker or FounderAssistantWorker(SkillRouter(self.integrations_manager))

    def handle_text(self, text: str, chat_id: str | int = "anonymous", user_name: str | None = None) -> OrchestrationResult:
        parsed = parse_command(text)
        command_name = parsed.name or infer_command(text)
        payload = parsed.arguments if parsed.source == "command" and parsed.arguments else text

        # **Handle /done command to flush buffered email**
        if command_name == "email-complete":
            buffered_content, _ = self.session_manager.flush_email_buffer(str(chat_id))
            if not buffered_content:
                response_text = "❌ No buffered email to process. Send an email with /email first."
                self.session_manager.append_event(str(chat_id), "user", text, command=command_name)
                self.session_manager.append_event(str(chat_id), "assistant", response_text, command=command_name)
                return OrchestrationResult(command_name=command_name, response_text=response_text)
            # Process buffered email
            payload = buffered_content
            command_name = "email"

        # **EMAIL BUFFERING: Handle multi-part emails from Telegram splitting**
        if command_name == "email":
            # Check if this might be a fragment of a long email
            if not self.session_manager.is_email_complete(payload):
                # Email is incomplete (missing Subject, From, or Body)
                existing_buffer = self.session_manager.get_email_buffer(str(chat_id))
                if existing_buffer:
                    # Append to existing buffer
                    self.session_manager.buffer_email_chunk(str(chat_id), payload)
                    combined_buffer = self.session_manager.get_email_buffer(str(chat_id))
                    self.session_manager.append_event(str(chat_id), "user", text, command=command_name)
                    
                    # Check if combined buffer is now complete
                    if self.session_manager.is_email_complete(combined_buffer):
                        # Combined email is complete - process it!
                        payload, _ = self.session_manager.flush_email_buffer(str(chat_id))
                        # Fall through to process it
                    else:
                        # Still waiting for more
                        response_text = "📩 Email fragment added. Please send more content or type /done to process."
                        return OrchestrationResult(command_name=command_name, response_text=response_text)
                else:
                    # First fragment - buffer it
                    self.session_manager.buffer_email_chunk(str(chat_id), payload)
                    self.session_manager.append_event(str(chat_id), "user", text, command=command_name)
                    response_text = "📩 Email fragment buffered. Send more content or type /done to process now."
                    return OrchestrationResult(command_name=command_name, response_text=response_text)
            else:
                # Email is complete - if there's a buffer, combine with it
                buffered_content, _ = self.session_manager.flush_email_buffer(str(chat_id))
                if buffered_content:
                    payload = buffered_content + "\n" + payload

        self.session_manager.append_event(str(chat_id), "user", text, command=command_name)
        response_text = self.worker.run(command_name, payload, context=load_context())
        self.session_manager.append_event(str(chat_id), "assistant", response_text, command=command_name)

        return OrchestrationResult(command_name=command_name, response_text=response_text)
