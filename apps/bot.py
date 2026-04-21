"""Telegram bot interface - single unified handler with atomic deduplication."""

from __future__ import annotations

import logging
import os
import threading
from datetime import datetime, timedelta

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from .orchestrator import CommandOrchestrator
from .response_templates import ONBOARDING_MESSAGE
from .upgrade_nudges import build_upgrade_nudge


LOGGER = logging.getLogger(__name__)

# Compatibility dedup state used by tests and legacy callers.
_MESSAGE_CACHE = {}  # {(chat_id, command, time_bucket): timestamp}
_MESSAGE_CACHE_LOCK = threading.Lock()
_CACHE_TTL_SECONDS = 5

# Runtime dedup state for Telegram updates.
_UPDATE_CACHE = {}  # {(chat_id, update_id): timestamp}
_UPDATE_CACHE_LOCK = threading.Lock()
_UPDATE_TTL_SECONDS = 30


def _cleanup_cache(cache: dict, cutoff_seconds: int) -> None:
    now = datetime.now()
    expired = [key for key, timestamp in cache.items() if (now - timestamp).total_seconds() > cutoff_seconds]
    for key in expired:
        cache.pop(key, None)


def _is_likely_duplicate(chat_id: int | str, command: str | None) -> bool:
    """Compatibility dedup helper for tests and legacy callers."""
    now = datetime.now()
    key = (str(chat_id), command, now.second // 5)

    with _MESSAGE_CACHE_LOCK:
        if key in _MESSAGE_CACHE:
            return True

        _MESSAGE_CACHE[key] = now
        _cleanup_cache(_MESSAGE_CACHE, _CACHE_TTL_SECONDS)
        return False


def _should_process_update(chat_id: str, update_id: int) -> bool:
    """Return False if this Telegram update was already processed."""
    key = (chat_id, update_id)

    with _UPDATE_CACHE_LOCK:
        if key in _UPDATE_CACHE:
            return False

        _UPDATE_CACHE[key] = datetime.now()
        _cleanup_cache(_UPDATE_CACHE, _UPDATE_TTL_SECONDS)
        return True


def _chunk_text(text: str, limit: int = 4000) -> list[str]:
    """Split text into chunks for Telegram's 4000 char limit."""
    if len(text) <= limit:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + limit)
        split_at = text.rfind("\n", start, end)
        if split_at <= start:
            split_at = end
        chunks.append(text[start:split_at])
        start = split_at
    return [chunk for chunk in chunks if chunk]


async def _send_reply(update: Update, text: str) -> None:
    """Send response to user in chunks if needed."""
    message = update.effective_message
    if message is None:
        LOGGER.warning("[SEND] No message to reply to")
        return
    
    chat_id = update.effective_chat.id if update.effective_chat else "unknown"
    LOGGER.info(f"[SEND_START] chat={chat_id} response_len={len(text)} chunks={len(_chunk_text(text))}")
    
    for i, chunk in enumerate(_chunk_text(text), 1):
        await message.reply_text(chunk, parse_mode=ParseMode.MARKDOWN)
        LOGGER.debug(f"[SEND_CHUNK {i}] chat={chat_id} chunk_size={len(chunk)}")
    
    LOGGER.info(f"[SEND_DONE] chat={chat_id}")


async def _send_upgrade_nudge(update: Update, command_name: str | None, response_text: str) -> None:
    """Send a separate upgrade message only for qualifying successful outputs."""
    nudge_text = build_upgrade_nudge(command_name, response_text)
    if not nudge_text:
        return

    message = update.effective_message
    if message is None:
        LOGGER.warning("[NUDGE] No message available to send upgrade nudge")
        return

    chat_id = update.effective_chat.id if update.effective_chat else "unknown"
    LOGGER.info(f"[NUDGE_START] chat={chat_id} command={command_name}")
    await message.reply_text(nudge_text)
    LOGGER.info(f"[NUDGE_DONE] chat={chat_id} command={command_name}")


async def _unified_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    SINGLE unified handler for ALL messages.
    Deduplication happens at the very start - before any processing.
    """
    if update.effective_message is None:
        LOGGER.debug("[HANDLER] No message")
        return
    
    chat_id = str(update.effective_chat.id) if update.effective_chat else "unknown"
    msg_id = update.effective_message.message_id
    update_id = update.update_id
    text = update.effective_message.text or ""
    
    LOGGER.info(f"[HANDLER_ENTRY] chat={chat_id} update_id={update_id} msg_id={msg_id} text={text[:80]}")
    
    # === IMMEDIATE DEDUPLICATION (FIRST THING) ===
    if not _should_process_update(chat_id, update_id):
        LOGGER.warning(f"[DEDUPLICATE] update_id={update_id} chat={chat_id} - SKIPPED (duplicate)")
        return
    
    # === NOW PROCESS ===
    user_name = update.effective_user.full_name if update.effective_user else "Unknown"
    LOGGER.info(f"[PROCESS] chat={chat_id} msg_id={msg_id} user={user_name}")
    
    try:
        orchestrator: CommandOrchestrator = context.application.bot_data["orchestrator"]
        result = orchestrator.handle_text(
            text,
            chat_id=chat_id,
            user_name=user_name,
        )
        
        response = result.response_text or "⚠️ No response generated."
        await _send_reply(update, response)
        await _send_upgrade_nudge(update, result.command_name, response)
        LOGGER.info(f"[HANDLER_SUCCESS] chat={chat_id} msg_id={msg_id}")
    except Exception as e:
        LOGGER.error(f"[HANDLER_ERROR] chat={chat_id}: {e}", exc_info=True)
        try:
            await _send_reply(update, f"❌ Error: {str(e)[:200]}")
        except Exception as e2:
            LOGGER.error(f"[SEND_ERROR] chat={chat_id}: {e2}", exc_info=True)


async def _start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    await _send_reply(update, ONBOARDING_MESSAGE)


def build_application(token: str | None = None) -> Application:
    """Build Telegram application with single unified handler."""
    bot_token = token or os.getenv("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN required")

    application = Application.builder().token(bot_token).build()
    application.bot_data["orchestrator"] = CommandOrchestrator()
    
    # === SINGLE HANDLER FOR EVERYTHING ===
    # This catches /start, /email, /research, /review, and all other text
    # No multiple handlers = no duplicate issues
    application.add_handler(MessageHandler(filters.TEXT, _unified_handler))
    
    application.add_error_handler(_error_handler)
    return application


async def _error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle errors."""
    LOGGER.exception(f"[ERROR] {context.error}")


def run_bot(token: str | None = None) -> None:
    """Start bot polling."""
    application = build_application(token)
    application.run_polling(drop_pending_updates=True)
