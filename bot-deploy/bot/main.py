"""
Main bot entry point.
Initializes the Discord bot, loads cogs, and handles events.
"""

import discord
from discord.ext import commands
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from bot.config import Config
from bot.database import db

log_level = getattr(logging, Config.LOG_LEVEL, logging.INFO)
logging.basicConfig(
    level=log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ModBot(commands.Bot):
    """Custom bot class with additional functionality."""
    
    def __init__(self):
        """Initialize the bot."""
        # Define intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True
        
        # Initialize bot
        super().__init__(
            command_prefix=Config.BOT_PREFIX,
            intents=intents,
            help_command=None  # We'll create a custom help command
        )
        
        self.config = Config
        self.db = db

    async def close(self):
        """Log graceful shutdowns before closing the Discord connection."""
        logger.info("Shutting down Discord bot...")
        await super().close()
        logger.info("Discord bot shutdown complete")
    
    async def setup_hook(self):
        """Setup hook called when bot is starting."""
        logger.info("Setting up bot...")

        def handle_loop_exception(_loop, context):
            message = context.get("message", "Unhandled asyncio exception")
            exception = context.get("exception")
            if exception:
                logger.error(message, exc_info=exception)
            else:
                logger.error(message)

        self.loop.set_exception_handler(handle_loop_exception)
        
        # Create database tables
        self.db.create_tables()
        logger.info("Database tables created/verified")
        
        
        # Load cogs
        cogs = [
            'bot.cogs.moderation',
            'bot.cogs.welcome',
            'bot.cogs.admin',
            'bot.cogs.utility',
            'bot.cogs.automod',
            'bot.cogs.webhooks',
            'bot.cogs.reaction_roles',
            'bot.cogs.announcements',
            'bot.cogs.invite_tracker',
            'bot.cogs.invite_commands',
            'bot.cogs.custom',
            'bot.cogs.ai_chatbot',
            'bot.cogs.audit_logs'
        ]

        
        for cog in cogs:
            try:
                await self.load_extension(cog)
                logger.info(f"Loaded cog: {cog}")
            except Exception as e:
                logger.error(f"Failed to load cog {cog}: {e}")
        
        # Sync slash commands
        # In development: sync to a specific guild for instant propagation
        # In production: always sync globally so all guilds receive the commands
        try:
            environment = self.config.ENVIRONMENT or "development"
            if environment == "development" and self.config.GUILD_ID:
                try:
                    guild_id = int(self.config.GUILD_ID)
                    guild = discord.Object(id=guild_id)
                    self.tree.copy_global_to(guild=guild)
                    synced = await self.tree.sync(guild=guild)
                    logger.info(f"[DEV] Synced {len(synced)} command(s) to guild {guild_id}")
                except ValueError:
                    logger.error(f"Invalid GUILD_ID specified: {self.config.GUILD_ID}")
            else:
                # Global sync — visible in ALL guilds (takes up to 1 hour to propagate)
                synced = await self.tree.sync()
                logger.info(f"[PROD] Synced {len(synced)} global command(s)")
        except Exception as e:
            logger.error(f"Failed to sync commands: {e}")
    
    async def on_ready(self):
        """Called when bot is ready."""
        logger.info(f"Logged in as {self.user} (ID: {self.user.id})")
        logger.info(f"Connected to {len(self.guilds)} guild(s)")
        
        # Set bot status
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="over the server | /help"
            )
        )
        
        logger.info("Bot is ready!")

    async def on_disconnect(self):
        """Called when the Discord gateway disconnects."""
        logger.warning("Discord gateway disconnected; discord.py will attempt to reconnect")

    async def on_resumed(self):
        """Called when a Discord gateway session is resumed."""
        logger.info("Discord gateway session resumed")

    async def on_error(self, event_method, *args, **kwargs):
        """Catch unexpected event errors so they are logged instead of going silent."""
        logger.exception("Unhandled exception in Discord event: %s", event_method)
    
    async def on_guild_join(self, guild: discord.Guild):
        """Called when bot joins a new guild."""
        logger.info(f"Joined new guild: {guild.name} (ID: {guild.id})")
        
        # Create default settings for the guild
        self.db.get_guild_settings(guild.id)
        
        # Try to send a welcome message to the first available channel
        for channel in guild.text_channels:
            if channel.permissions_for(guild.me).send_messages:
                embed = discord.Embed(
                    title="👋 Thanks for adding me!",
                    description=(
                        "I'm a professional moderation bot with a web dashboard.\n\n"
                        "**Getting Started:**\n"
                        "• Use `/help` to see all commands\n"
                        "• Use `/setup` to configure the bot\n"
                        "• Visit the dashboard to manage settings\n\n"
                        "**Key Features:**\n"
                        "✅ Advanced moderation tools\n"
                        "✅ Welcome system\n"
                        "✅ Anti-spam & anti-link\n"
                        "✅ Web dashboard\n"
                        "✅ And much more!"
                    ),
                    color=Config.EMBED_COLOR
                )
                embed.set_footer(text="Use /help to get started")
                
                try:
                    await channel.send(embed=embed)
                    break
                except:
                    continue
    
    async def on_guild_remove(self, guild: discord.Guild):
        """Called when bot is removed from a guild."""
        logger.info(f"Removed from guild: {guild.name} (ID: {guild.id})")
    
    async def on_command_error(self, ctx: commands.Context, error: commands.CommandError):
        """Global error handler for prefix commands."""
        if isinstance(error, commands.CommandNotFound):
            return
        
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ You don't have permission to use this command.")
        elif isinstance(error, commands.BotMissingPermissions):
            await ctx.send("❌ I don't have the required permissions to execute this command.")
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"❌ Missing required argument: {error.param.name}")
        else:
            logger.error(f"Unhandled error: {error}", exc_info=error)
            await ctx.send("❌ An error occurred while executing the command.")


def main():
    """Main entry point."""
    if not Config.DISCORD_TOKEN:
        logger.critical("DISCORD_TOKEN is not set. Configure it in Render environment variables.")
        sys.exit(1)

    try:
        # Create bot instance
        bot = ModBot()
        
        # Run bot
        logger.info("Starting Discord bot worker...")
        bot.run(Config.DISCORD_TOKEN, reconnect=True)
        logger.info("Discord bot worker stopped")
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.critical(f"Fatal bot error: {e}", exc_info=e)
        sys.exit(1)


if __name__ == "__main__":
    main()
