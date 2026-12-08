"""
Minimal configuration for the Welcome & Audit Logs Discord bot.
"""

import logging
import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class Config:
    """Bot configuration class."""

    DISCORD_TOKEN = (os.getenv("DISCORD_TOKEN") or "").strip() or None

    _default_db_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "bot.db")
    ).replace("\\", "/")
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_default_db_path}")

    BOT_PREFIX = os.getenv("BOT_PREFIX", "!")
    EMBED_COLOR = int(os.getenv("EMBED_COLOR", "0x5865F2"), 16)
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    ENVIRONMENT = os.getenv("ENVIRONMENT", "production")
    GUILD_ID = os.getenv("GUILD_ID")
