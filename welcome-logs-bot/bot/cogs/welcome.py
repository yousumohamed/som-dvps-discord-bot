"""
Welcome cog for handling member join events and welcome messages.
"""

import discord
from discord.ext import commands
import logging

from bot.utils.embeds import create_welcome_embed

logger = logging.getLogger(__name__)


class Welcome(commands.Cog):
    """Welcome system for new members."""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.processing = set() # Debounce set

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        """Handle member join event."""
        if member.id in self.processing:
            return
        self.processing.add(member.id)
        
        # Remove from set after 5 seconds
        self.bot.loop.call_later(5, lambda: self.processing.discard(member.id))

        guild = member.guild
        
        # Get guild settings
        settings = self.db.get_guild_settings(guild.id)
        
        # Check if welcome is enabled
        if not settings.welcome_enabled:
            return
        
        # Get welcome channel
        if not settings.welcome_channel_id:
            return
        
        welcome_channel = guild.get_channel(settings.welcome_channel_id)
        
        if not welcome_channel:
            logger.warning(f"Welcome channel {settings.welcome_channel_id} not found in guild {guild.id}")
            return
        
        # Check permissions
        if not welcome_channel.permissions_for(guild.me).send_messages:
            logger.warning(f"No permission to send messages in welcome channel for guild {guild.id}")
            return
        
        try:
            # Create welcome embed
            # Log the raw DB value so we can debug what's being stored
            raw_image_url = settings.welcome_image_url
            logger.info(f"[DEBUG] welcome_image_url from DB: {repr(raw_image_url)}")
            logger.info(f"[DEBUG] welcome_embed_color from DB: {repr(settings.welcome_embed_color)}")
            
            # Safely parse the embed color
            try:
                welcome_color = int(settings.welcome_embed_color.lstrip('#'), 16) if settings.welcome_embed_color else None
            except (ValueError, AttributeError):
                logger.warning(f"Invalid embed color '{settings.welcome_embed_color}', using default")
                welcome_color = None
            
            embed = create_welcome_embed(
                member,
                settings.welcome_message,
                image_url=raw_image_url,
                color=welcome_color
            )
            
            # Check if we should ping the user (if {user} or {mention} is used)
            content = None
            if settings.welcome_message and ("{user}" in settings.welcome_message or "{mention}" in settings.welcome_message):
                content = member.mention
            
            # Send welcome message
            await welcome_channel.send(content=content, embed=embed)
            
            logger.info(f"Sent welcome message for {member.id} in guild {guild.id}")
            
        except Exception as e:
            logger.error(f"Error sending welcome message: {e}", exc_info=True)
        
        # Auto-role assignment
        if member.bot:
            # Logic for BOTS
            if settings.auto_bot_role_id:
                try:
                    role = guild.get_role(settings.auto_bot_role_id)
                    if role:
                        await member.add_roles(role, reason="Auto-role for bots")
                        logger.info(f"Assigned bot auto-role {role.id} to {member.id} in guild {guild.id}")
                except Exception as e:
                    logger.error(f"Error assigning bot auto-role: {e}")
        else:
            # Logic for HUMANS
            if settings.auto_role_id:
                try:
                    role = guild.get_role(settings.auto_role_id)
                    if role:
                        await member.add_roles(role, reason="Auto-role for humans")
                        logger.info(f"Assigned human auto-role {role.id} to {member.id} in guild {guild.id}")
                except Exception as e:
                    logger.error(f"Error assigning human auto-role: {e}")
    
    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        """Handle member leave event (optional logging)."""
        guild = member.guild
        
        # Get guild settings
        settings = self.db.get_guild_settings(guild.id)
        
        # Get log channel
        if not settings.log_channel_id:
            return
        
        log_channel = guild.get_channel(settings.log_channel_id)
        
        if not log_channel:
            return
        
        try:
            # Create leave embed
            embed = discord.Embed(
                title="👋 Member Left",
                description=f"{member.mention} ({member.name})",
                color=discord.Color.red()
            )
            
            embed.add_field(
                name="Account Created",
                value=discord.utils.format_dt(member.created_at, style='R'),
                inline=True
            )
            
            embed.add_field(
                name="Joined Server",
                value=discord.utils.format_dt(member.joined_at, style='R') if member.joined_at else "Unknown",
                inline=True
            )
            
            embed.add_field(
                name="Member Count",
                value=str(guild.member_count),
                inline=True
            )
            
            if member.avatar:
                embed.set_thumbnail(url=member.avatar.url)
            
            embed.set_footer(text=f"ID: {member.id}")
            
            await log_channel.send(embed=embed)
            
        except Exception as e:
            logger.error(f"Error sending leave message: {e}")


async def setup(bot):
    """Load the cog."""
    await bot.add_cog(Welcome(bot))
