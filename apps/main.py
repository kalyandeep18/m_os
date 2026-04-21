"""Entrypoint for the M' OS command bot."""

from __future__ import annotations

import fcntl
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.bot import run_bot


_STARTUP_LOCK_HANDLE = None


def _acquire_startup_lock() -> bool:
    """Prevent multiple bot pollers from starting at the same time."""
    global _STARTUP_LOCK_HANDLE

    lock_path = Path("/tmp/m_os_bot.lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)

    handle = lock_path.open("w")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("Bot is already running. Refusing to start a second instance.")
        handle.close()
        return False

    handle.write(str(os.getpid()))
    handle.flush()
    _STARTUP_LOCK_HANDLE = handle
    return True


def main() -> int:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    print("M' OS is starting...")
    print("Booting command runtime...")

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("TELEGRAM_BOT_TOKEN is not set. Configure .env before running the bot.")
        return 1

    if not _acquire_startup_lock():
        return 1

    run_bot(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
