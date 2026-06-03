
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
                response_text = command.response
                
                # Simple variable replacement
                response_text = response_text.replace("{user}", message.author.mention)
                response_text = response_text.replace("{user.name}", message.author.name)
                response_text = response_text.replace("{channel}", message.channel.mention)
                response_text = response_text.replace("{server}", message.guild.name)

                # Check if embed
                # We use getattr in case of DB migration lag for persisted DBs
                send_as_embed = getattr(command, 'send_as_embed', False)
                image_url = getattr(command, 'image_url', None)

                if send_as_embed:
                    # Create Embed
                    # We assume response_text is the description
                    from bot.config import Config
                    embed = discord.Embed(
                        description=response_text,
                        color=Config.EMBED_COLOR
                    )
                    
                    if image_url:
                        embed.set_image(url=image_url)
                        
                    await message.channel.send(embed=embed)
                else:
                    # Text only (or Text + Image attachment via URL)
                    content = response_text
                    if image_url:
                        content += f"\n{image_url}"
                        
                    await message.channel.send(content)
                
        except Exception as e:
            logger.error(f"Error in custom commands listener: {e}")
        finally:
            session.close()

    @app_commands.command(name="use", description="Use a custom command")
    @app_commands.describe(command_name="The name of the custom command")
    async def use_command(self, interaction: discord.Interaction, command_name: str):
        """Use a custom command via slash command (with preview)."""
        # We need to defer since DB might be slow-ish, though usually fast enough
        # But for text response we want instant.
        
        session = db.get_session()
        try:
            # Find the command
            # Users might type "wifi" or "wifi (Custom Command)" depending on autocomplete
            # logic below handles exact match
            
            cmd = session.query(CustomCommand).filter_by(
                guild_id=interaction.guild.id,
                name=command_name
            ).first()
            
            if not cmd:
                await interaction.response.send_message(f"❌ Command `{command_name}` not found.", ephemeral=True)
                return

            # Logic Shared with on_message (DRY this if possible, but copy-paste is safer for now to avoid breaking existing)
            response_text = cmd.response
            response_text = response_text.replace("{user}", interaction.user.mention)
            response_text = response_text.replace("{user.name}", interaction.user.name)
            response_text = response_text.replace("{channel}", interaction.channel.mention)
            response_text = response_text.replace("{server}", interaction.guild.name)

            send_as_embed = getattr(cmd, 'send_as_embed', False)
            image_url = getattr(cmd, 'image_url', None)

            if send_as_embed:
                from bot.config import Config
                embed = discord.Embed(
                    description=response_text,
                    color=Config.EMBED_COLOR
                )
                if image_url:
                    embed.set_image(url=image_url)
                await interaction.response.send_message(embed=embed)
            else:
                content = response_text
                if image_url:
                    content += f"\n{image_url}"
                await interaction.response.send_message(content)
                
        except Exception as e:
            logger.error(f"Error in /use command: {e}")
            await interaction.response.send_message("❌ An error occurred.", ephemeral=True)
        finally:
            session.close()

    @use_command.autocomplete('command_name')
    async def use_command_autocomplete(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        if not interaction.guild:
            return []
            
        session = db.get_session()
        try:
            # Filter matches
            query = session.query(CustomCommand).filter_by(guild_id=interaction.guild.id)
            if current:
                query = query.filter(CustomCommand.name.ilike(f"%{current}%"))
            
            commands = query.limit(25).all()
            
            return [
                app_commands.Choice(name=cmd.name, value=cmd.name)
                for cmd in commands
            ]
        except Exception as e:
            logger.error(f"Autocomplete error: {e}")
            return []
        finally:
            session.close()

async def setup(bot):
    await bot.add_cog(CustomCommands(bot))
