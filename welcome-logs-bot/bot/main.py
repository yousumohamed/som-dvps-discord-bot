"""
Main bot entry point for the Welcome & Audit Logs bot.
"""

import discord
from discord.ext import commands
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from bot.config import Config
from bot.database import db

log_level = getattr(logging, Config.LOG_LEVEL, logging.INFO)
logging.basicConfig(
    level=log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


class WelcomeLogsBot(commands.Bot):
    """Lightweight bot running only Welcome and Audit Logs cogs."""

    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True

        super().__init__(
            command_prefix=Config.BOT_PREFIX,
            intents=intents,
            help_command=None,
        )

        self.config = Config
        self.db = db

    async def close(self):
        logger.info("Shutting down Welcome & Logs bot...")
        await super().close()
        logger.info("Discord bot shutdown complete")

    async def setup_hook(self):
        logger.info("Setting up Welcome & Logs bot...")

        self.db.create_tables()
        logger.info("Database tables created/verified")

        cogs = [
            "bot.cogs.welcome",
            "bot.cogs.audit_logs",
        ]

        for cog in cogs:
            try:
                await self.load_extension(cog)
                logger.info(f"Loaded cog: {cog}")
            except Exception as e:
                logger.error(f"Failed to load cog {cog}: {e}")

    async def on_ready(self):
        logger.info(f"Logged in as {self.user} (ID: {self.user.id})")
        logger.info(f"Connected to {len(self.guilds)} guild(s)")

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="welcome & server logs",
            )
        )
        logger.info("Bot is ready!")

    async def on_disconnect(self):
        logger.warning("Discord gateway disconnected; discord.py will attempt to reconnect")

    async def on_resumed(self):
        logger.info("Discord gateway session resumed")

    async def on_error(self, event_method, *args, **kwargs):
        logger.exception("Unhandled exception in Discord event: %s", event_method)
