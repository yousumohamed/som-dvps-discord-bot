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
    
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        """Handle member join event."""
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
            embed = create_welcome_embed(
                member,
                settings.welcome_message,
                image_url=settings.welcome_image_url
            )
            
            # Check if we should ping the user (if {user} or {mention} is used)
            content = None
            if settings.welcome_message and ("{user}" in settings.welcome_message or "{mention}" in settings.welcome_message):
                content = member.mention
            
            # Send welcome message
            await welcome_channel.send(content=content, embed=embed)
            
            logger.info(f"Sent welcome message for {member.id} in guild {guild.id}")
            
        except Exception as e:
            logger.error(f"Error sending welcome message: {e}")
        
        # Auto-role assignment
        # Check if member is a bot or a real user
        if member.bot:
            # Assign bot role if configured
            if settings.auto_bot_role_id:
                role = guild.get_role(settings.auto_bot_role_id)
                
                if role:
                    try:
                        await member.add_roles(role, reason="Auto-role for bots on join")
                        logger.info(f"Assigned bot auto-role {role.id} to {member.id} in guild {guild.id}")
                    except discord.Forbidden:
                        logger.warning(f"No permission to assign bot auto-role in guild {guild.id}")
                    except Exception as e:
                        logger.error(f"Error assigning bot auto-role: {e}")
        else:
            # Assign member role if configured
            if settings.auto_role_id:
                role = guild.get_role(settings.auto_role_id)
                
                if role:
                    try:
                        await member.add_roles(role, reason="Auto-role for members on join")
                        logger.info(f"Assigned member auto-role {role.id} to {member.id} in guild {guild.id}")
                    except discord.Forbidden:
                        logger.warning(f"No permission to assign member auto-role in guild {guild.id}")
                    except Exception as e:
                        logger.error(f"Error assigning member auto-role: {e}")
    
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
