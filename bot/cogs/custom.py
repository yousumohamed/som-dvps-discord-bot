
import discord
from discord import app_commands
from discord.ext import commands
from bot.database import db, CustomCommand
import logging

logger = logging.getLogger(__name__)

class CustomCommands(commands.Cog):
    """System for user-defined custom text commands."""

    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """Listen for custom commands."""
        # Ignore bot messages
        if message.author.bot:
            return

        # Check for command prefix
        # We assume the prefix is '!' or whatever is configured, but Custom Commands often work without prefix?
        # Standard practice: Use the bot's configured prefix standard behavior, 
        # BUT since we are in on_message, we need to manually check or allow simple triggers.
        # Let's support BOTH: "trigger" (if settings allow?) or "!trigger".
        # For safety and "Chat Bot" style, let's stick to PREFIX-based triggers to avoid spam,
        # UNLESS the user wants keyword matching.
        # Given the request "making commands", usually means "!command".
        
        # Get guid settings
        if not message.guild:
            return

        # We can implement a caching layer here for performance, but DB query is fine for low scale.
        session = db.get_session()
        try:
            # We look for exact matches of word 1 (the command)
            # e.g. "!wifi parameters..." -> name="wifi"
            
            content = message.content.strip()
            if not content:
                return

            # Check if it starts with prefix
            # We'll use the bot's standard command prefix for consistency
            prefix = self.bot.command_prefix
            if callable(prefix):
                 # This might be async or complex if dynamic, but usually it's static in this bot
                 prefix = "!" # Fallback
            
            # Simple prefix check
            trigger = None
            
            # 1. Check Configured Prefix
            config_prefix = "!" # Default
            settings = db.get_guild_settings(message.guild.id)
            if settings and settings.prefix:
                config_prefix = settings.prefix
            
            if content.startswith(config_prefix):
                # "!wifi" -> "wifi"
                trigger = content[len(config_prefix):].split(" ")[0].lower()
            
            if not trigger:
                return
                
            # Query DB
            command = session.query(CustomCommand).filter_by(
                guild_id=message.guild.id,
                name=trigger
            ).first()
            
            if command:
                # Process response
                response = command.response
                
                # Simple variable replacement
                response = response.replace("{user}", message.author.mention)
                response = response.replace("{user.name}", message.author.name)
                response = response.replace("{channel}", message.channel.mention)
                
                await message.channel.send(response)
                
        except Exception as e:
            logger.error(f"Error in custom commands listener: {e}")
        finally:
            session.close()

async def setup(bot):
    await bot.add_cog(CustomCommands(bot))
