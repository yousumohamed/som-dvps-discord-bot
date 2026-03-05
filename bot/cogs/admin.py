"""
Admin cog for server configuration and management.
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging

from bot.utils.checks import is_admin, send_error_embed, send_success_embed
from bot.config import Config

logger = logging.getLogger(__name__)


class Admin(commands.Cog):
    """Admin commands for server configuration."""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
    
    @app_commands.command(name="setup", description="Initial server setup wizard")
    @is_admin()
    async def setup(self, interaction: discord.Interaction):
        """Initial server setup."""
        guild = interaction.guild
        
        embed = discord.Embed(
            title="⚙️ Server Setup",
            description=(
                "Welcome to the setup wizard! Here's what you can configure:\n\n"
                "**Moderation:**\n"
                "• `/setlogchannel` - Set moderation log channel\n\n"
                "**Welcome System:**\n"
                "• `/setwelcomechannel` - Set welcome channel\n"
                "• `/setwelcomemessage` - Set custom welcome message\n"
                "• `/setautorole` - Set auto-role for new members\n"
                "• `/togglewelcome` - Enable/disable welcome system\n\n"
                "**Security:**\n"
                "• `/toggleantispam` - Enable/disable anti-spam\n"
                "• `/toggleantilink` - Enable/disable anti-link\n\n"
                "**Dashboard:**\n"
                'Please visit "https://som-dvps.vercel.app/" for more options!'
                "**Created by som-dvps**\n"
                "• `/Created by som-dvps`"
                "- Join our discord server https://discord.gg/wpgrKAQpmj"
            ),
            color=Config.EMBED_COLOR
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="setlogchannel", description="Set the moderation log channel")
    @app_commands.describe(channel="The channel for moderation logs")
    @is_admin()
    async def setlogchannel(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel
    ):
        """Set the moderation log channel."""
        guild = interaction.guild
        
        # Update database
        self.db.update_guild_settings(guild.id, log_channel_id=channel.id)
        
        await send_success_embed(
            interaction,
            f"Moderation log channel set to {channel.mention}"
        )
        
        logger.info(f"Log channel set to {channel.id} in guild {guild.id}")
    
    @app_commands.command(name="setwelcomechannel", description="Set the welcome channel")
    @app_commands.describe(channel="The channel for welcome messages")
    @is_admin()
    async def setwelcomechannel(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel
    ):
        """Set the welcome channel."""
        guild = interaction.guild
        
        # Update database
        self.db.update_guild_settings(guild.id, welcome_channel_id=channel.id)
        
        await send_success_embed(
            interaction,
            f"Welcome channel set to {channel.mention}"
        )
        
        logger.info(f"Welcome channel set to {channel.id} in guild {guild.id}")
    
    @app_commands.command(name="setwelcomemessage", description="Set custom welcome message")
    @app_commands.describe(message="Custom welcome message (use {user} for mention, {server} for server name)")
    @is_admin()
    async def setwelcomemessage(
        self,
        interaction: discord.Interaction,
        message: str
    ):
        """Set custom welcome message."""
        guild = interaction.guild
        
        # Process placeholders for preview
        preview_message = message.replace("{user}", interaction.user.mention)
        preview_message = preview_message.replace("{server}", guild.name)
        
        # Update database
        self.db.update_guild_settings(guild.id, welcome_message=message)
        
        embed = discord.Embed(
            title="✅ Welcome Message Updated",
            description="**Preview:**\n" + preview_message,
            color=discord.Color.green()
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
        logger.info(f"Welcome message updated in guild {guild.id}")
    
    @app_commands.command(name="setautorole", description="Set auto-role for new members")
    @app_commands.describe(role="The role to assign to new members")
    @is_admin()
    async def setautorole(
        self,
        interaction: discord.Interaction,
        role: discord.Role
    ):
        """Set auto-role for new members."""
        guild = interaction.guild
        
        # Check if bot can assign this role
        if role >= guild.me.top_role:
            await send_error_embed(
                interaction,
                "I cannot assign this role as it's higher than or equal to my highest role."
            )
            return
        
        # Update database
        self.db.update_guild_settings(guild.id, auto_role_id=role.id)
        
        await send_success_embed(
            interaction,
            f"Auto-role set to {role.mention}\nNew members will automatically receive this role."
        )
        
        logger.info(f"Auto-role set to {role.id} in guild {guild.id}")
    
    @app_commands.command(name="togglewelcome", description="Enable or disable welcome system")
    @app_commands.describe(enabled="Enable or disable welcome messages")
    @is_admin()
    async def togglewelcome(
        self,
        interaction: discord.Interaction,
        enabled: bool
    ):
        """Toggle welcome system."""
        guild = interaction.guild
        
        # Update database
        self.db.update_guild_settings(guild.id, welcome_enabled=enabled)
        
        status = "enabled" if enabled else "disabled"
        await send_success_embed(
            interaction,
            f"Welcome system has been **{status}**"
        )
        
        logger.info(f"Welcome system {status} in guild {guild.id}")
    
    @app_commands.command(name="toggleantispam", description="Enable or disable anti-spam")
    @app_commands.describe(enabled="Enable or disable anti-spam protection")
    @is_admin()
    async def toggleantispam(
        self,
        interaction: discord.Interaction,
        enabled: bool
    ):
        """Toggle anti-spam."""
        guild = interaction.guild
        
        # Update database
        self.db.update_guild_settings(guild.id, anti_spam_enabled=enabled)
        
        status = "enabled" if enabled else "disabled"
        await send_success_embed(
            interaction,
            f"Anti-spam protection has been **{status}**"
        )
        
        logger.info(f"Anti-spam {status} in guild {guild.id}")
    
    @app_commands.command(name="toggleantilink", description="Enable or disable anti-link")
    @app_commands.describe(enabled="Enable or disable anti-link protection")
    @is_admin()
    async def toggleantilink(
        self,
        interaction: discord.Interaction,
        enabled: bool
    ):
        """Toggle anti-link."""
        guild = interaction.guild
        
        # Update database
        self.db.update_guild_settings(guild.id, anti_link_enabled=enabled)
        
        status = "enabled" if enabled else "disabled"
        await send_success_embed(
            interaction,
            f"Anti-link protection has been **{status}**"
        )
        
        logger.info(f"Anti-link {status} in guild {guild.id}")
    
    @app_commands.command(name="settings", description="View current server settings")
    @is_admin()
    async def settings(self, interaction: discord.Interaction):
        """View current server settings."""
        guild = interaction.guild
        settings = self.db.get_guild_settings(guild.id)
        
        embed = discord.Embed(
            title="⚙️ Server Settings",
            color=Config.EMBED_COLOR
        )
        
        # Log channel
        log_channel = guild.get_channel(settings.log_channel_id) if settings.log_channel_id else None
        embed.add_field(
            name="📝 Log Channel",
            value=log_channel.mention if log_channel else "Not set",
            inline=True
        )
        
        # Welcome channel
        welcome_channel = guild.get_channel(settings.welcome_channel_id) if settings.welcome_channel_id else None
        embed.add_field(
            name="👋 Welcome Channel",
            value=welcome_channel.mention if welcome_channel else "Not set",
            inline=True
        )
        
        # Welcome status
        embed.add_field(
            name="Welcome Status",
            value="✅ Enabled" if settings.welcome_enabled else "❌ Disabled",
            inline=True
        )
        
        # Auto-role
        auto_role = guild.get_role(settings.auto_role_id) if settings.auto_role_id else None
        embed.add_field(
            name="🎭 Auto-Role",
            value=auto_role.mention if auto_role else "Not set",
            inline=True
        )
        
        # Anti-spam
        embed.add_field(
            name="🛡️ Anti-Spam",
            value="✅ Enabled" if settings.anti_spam_enabled else "❌ Disabled",
            inline=True
        )
        
        # Anti-link
        embed.add_field(
            name="🔗 Anti-Link",
            value="✅ Enabled" if settings.anti_link_enabled else "❌ Disabled",
            inline=True
        )
        
        # Prefix
        embed.add_field(
            name="Prefix",
            value=f"`{settings.prefix}`",
            inline=True
        )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    """Load the cog."""
    await bot.add_cog(Admin(bot))
