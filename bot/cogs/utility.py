things i need to fix"""
Utility cog with helpful commands.
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
import time

from bot.utils.embeds import create_base_embed, create_help_embed, create_stats_embed
from bot.utils.checks import is_command_enabled
from bot.config import Config

logger = logging.getLogger(__name__)


class Utility(commands.Cog):
    """Utility commands."""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.start_time = time.time()
    
    @app_commands.command(name="ping", description="Check bot latency")
    @is_command_enabled()
    async def ping(self, interaction: discord.Interaction):
        """Check bot latency."""
        latency = round(self.bot.latency * 1000)
        
        embed = create_base_embed(
            title="🏓 Pong!",
            description=f"Latency: **{latency}ms**",
            color=Config.EMBED_COLOR
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="help", description="Show help menu")
    @app_commands.describe(category="Command category to view")
    async def help(
        self,
        interaction: discord.Interaction,
        category: str = None
    ):
        """Show help menu."""
        if not category:
            embed = create_help_embed()
            
            embed.add_field(
                name="📚 How to Use",
                value="Use `/help <category>` to see commands in a specific category.\nExample: `/help moderation`",
                inline=False
            )
            
            embed.add_field(
                name="🔗 Links",
                value=f"[Dashboard]({Config.DASHBOARD_URL}) • [Support Server](https://discord.gg/your-server)",
                inline=False
            )
            
        else:
            category_lower = category.lower()
            
            if category_lower == "moderation":
                embed = create_base_embed(
                    title="🛡️ Moderation Commands",
                    color=Config.EMBED_COLOR
                )
                
                commands_list = [
                    ("ban", "Ban a user from the server"),
                    ("kick", "Kick a user from the server"),
                    ("mute", "Timeout a user (mute them)"),
                    ("unmute", "Remove timeout from a user"),
                    ("warn", "Warn a user"),
                    ("warnings", "View warnings for a user"),
                    ("clear", "Bulk delete messages"),
                    ("lock", "Lock a channel"),
                    ("unlock", "Unlock a channel")
                ]
                
                for cmd, desc in commands_list:
                    embed.add_field(name=f"/{cmd}", value=desc, inline=False)
            
            elif category_lower == "admin":
                embed = create_base_embed(
                    title="⚙️ Admin Commands",
                    color=Config.EMBED_COLOR
                )
                
                commands_list = [
                    ("setup", "Initial server setup wizard"),
                    ("setlogchannel", "Set moderation log channel"),
                    ("setwelcomechannel", "Set welcome channel"),
                    ("setwelcomemessage", "Set custom welcome message"),
                    ("setautorole", "Set auto-role for new members"),
                    ("togglewelcome", "Enable/disable welcome system"),
                    ("toggleantispam", "Enable/disable anti-spam"),
                    ("toggleantilink", "Enable/disable anti-link"),
                    ("settings", "View current server settings")
                ]
                
                for cmd, desc in commands_list:
                    embed.add_field(name=f"/{cmd}", value=desc, inline=False)
            
            elif category_lower == "utility":
                embed = create_base_embed(
                    title="🔧 Utility Commands",
                    color=Config.EMBED_COLOR
                )
                
                commands_list = [
                    ("ping", "Check bot latency"),
                    ("help", "Show this help menu"),
                    ("stats", "View server statistics"),
                    ("userinfo", "View user information"),
                    ("serverinfo", "View server information")
                ]
                
                for cmd, desc in commands_list:
                    embed.add_field(name=f"/{cmd}", value=desc, inline=False)
            
            elif category_lower == "giveaways":
                embed = create_base_embed(
                    title="🎉 Giveaway Commands",
                    color=Config.EMBED_COLOR
                )
                
                commands_list = [
                    ("giveaway", "Start a new giveaway"),
                    ("gended", "End a giveaway immediately"),
                    ("greroll", "Reroll a giveaway winner")
                ]
                
                for cmd, desc in commands_list:
                    embed.add_field(name=f"/{cmd}", value=desc, inline=False)

            elif category_lower == "webhooks":
                embed = create_base_embed(
                    title="🔗 Webhook Commands",
                    color=Config.EMBED_COLOR
                )
                
                commands_list = [
                    ("webhook-create", "Create a webhook"),
                    ("say", "Send a message via webhook"),
                    ("impersonate", "Impersonate a user")
                ]
                
                for cmd, desc in commands_list:
                    embed.add_field(name=f"/{cmd}", value=desc, inline=False)

            elif category_lower == "reaction_roles":
                embed = create_base_embed(
                    title="🎭 Reaction Role Commands",
                    color=Config.EMBED_COLOR
                )
                
                commands_list = [
                    ("rr-add", "Add a reaction role"),
                    ("rr-remove", "Remove a reaction role")
                ]
                
                for cmd, desc in commands_list:
                    embed.add_field(name=f"/{cmd}", value=desc, inline=False)

            elif category_lower == "announcements":
                embed = create_base_embed(
                    title="📢 Announcement Commands",
                    color=Config.EMBED_COLOR
                )
                
                commands_list = [
                    ("announce", "Create and send an announcement")
                ]
                
                for cmd, desc in commands_list:
                    embed.add_field(name=f"/{cmd}", value=desc, inline=False)

            else:
                embed = create_base_embed(
                    title="❌ Unknown Category",
                    description="Available: `moderation`, `admin`, `utility`, `giveaways`, `webhooks`, `reaction_roles`, `announcements`",
                    color=discord.Color.red()
                )
        
        await interaction.response.send_message(embed=embed, ephemeral=True)
    
    @app_commands.command(name="stats", description="View server statistics")
    @is_command_enabled()
    async def stats(self, interaction: discord.Interaction):
        """View server statistics."""
        guild = interaction.guild
        
        embed = create_stats_embed(guild)
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="userinfo", description="View user information")
    @app_commands.describe(user="The user to get information about")
    @is_command_enabled()
    async def userinfo(
        self,
        interaction: discord.Interaction,
        user: discord.Member = None
    ):
        """View user information."""
        target = user or interaction.user
        
        embed = create_base_embed(
            title=f"👤 User Information - {target.name}",
            color=target.color if target.color != discord.Color.default() else Config.EMBED_COLOR
        )
        
        # Basic info
        embed.add_field(name="Username", value=str(target), inline=True)
        embed.add_field(name="ID", value=str(target.id), inline=True)
        embed.add_field(name="Nickname", value=target.nick or "None", inline=True)
        
        # Dates
        embed.add_field(
            name="Account Created",
            value=discord.utils.format_dt(target.created_at, style='R'),
            inline=True
        )
        
        if target.joined_at:
            embed.add_field(
                name="Joined Server",
                value=discord.utils.format_dt(target.joined_at, style='R'),
                inline=True
            )
        
        # Roles
        roles = [role.mention for role in target.roles[1:]]  # Exclude @everyone
        embed.add_field(
            name=f"Roles ({len(roles)})",
            value=" ".join(roles) if roles else "None",
            inline=False
        )
        
        # Status
        status_emoji = {
            discord.Status.online: "🟢",
            discord.Status.idle: "🟡",
            discord.Status.dnd: "🔴",
            discord.Status.offline: "⚫"
        }
        
        embed.add_field(
            name="Status",
            value=f"{status_emoji.get(target.status, '⚫')} {target.status.name.capitalize()}",
            inline=True
        )
        
        # Top role
        embed.add_field(
            name="Top Role",
            value=target.top_role.mention,
            inline=True
        )
        
        # Bot?
        embed.add_field(
            name="Bot",
            value="Yes" if target.bot else "No",
            inline=True
        )
        
        if target.avatar:
            embed.set_thumbnail(url=target.avatar.url)
        
        embed.set_footer(text=f"Requested by {interaction.user}")
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="serverinfo", description="View server information")
    @is_command_enabled()
    async def serverinfo(self, interaction: discord.Interaction):
        """View server information."""
        guild = interaction.guild
        
        embed = create_base_embed(
            title=f"ℹ️ Server Information - {guild.name}",
            color=Config.EMBED_COLOR
        )
        
        # Basic info
        embed.add_field(name="Server ID", value=str(guild.id), inline=True)
        embed.add_field(name="Owner", value=guild.owner.mention if guild.owner else "Unknown", inline=True)
        embed.add_field(name="Region", value=str(guild.preferred_locale), inline=True)
        
        # Dates
        embed.add_field(
            name="Created",
            value=discord.utils.format_dt(guild.created_at, style='R'),
            inline=True
        )
        
        # Members
        total_members = guild.member_count
        bots = len([m for m in guild.members if m.bot])
        humans = total_members - bots
        
        embed.add_field(
            name="Members",
            value=f"Total: {total_members}\nHumans: {humans}\nBots: {bots}",
            inline=True
        )
        
        # Channels
        text_channels = len(guild.text_channels)
        voice_channels = len(guild.voice_channels)
        categories = len(guild.categories)
        
        embed.add_field(
            name="Channels",
            value=f"Text: {text_channels}\nVoice: {voice_channels}\nCategories: {categories}",
            inline=True
        )
        
        # Boost info
        embed.add_field(
            name="Boost Status",
            value=f"Level: {guild.premium_tier}\nBoosts: {guild.premium_subscription_count or 0}",
            inline=True
        )
        
        # Other
        embed.add_field(name="Roles", value=str(len(guild.roles)), inline=True)
        embed.add_field(name="Emojis", value=str(len(guild.emojis)), inline=True)
        
        # Features
        if guild.features:
            features = ", ".join([f.replace("_", " ").title() for f in guild.features[:5]])
            if len(guild.features) > 5:
                features += f" (+{len(guild.features) - 5} more)"
            embed.add_field(name="Features", value=features, inline=False)
        
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        
        if guild.banner:
            embed.set_image(url=guild.banner.url)
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="uptime", description="Check bot uptime")
    @is_command_enabled()
    async def uptime(self, interaction: discord.Interaction):
        """Check bot uptime."""
        uptime_seconds = int(time.time() - self.start_time)
        
        days = uptime_seconds // 86400
        hours = (uptime_seconds % 86400) // 3600
        minutes = (uptime_seconds % 3600) // 60
        seconds = uptime_seconds % 60
        
        uptime_str = f"{days}d {hours}h {minutes}m {seconds}s"
        
        embed = create_base_embed(
            title="⏰ Bot Uptime",
            description=f"The bot has been online for:\n**{uptime_str}**",
            color=Config.EMBED_COLOR
        )
        
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="active-dev-badge", description="Go through the simplified process of claiming the Active Developer Badge")
    @is_command_enabled()
    async def active_dev_badge(self, interaction: discord.Interaction):
        """Guide to claim the Active Developer Badge."""
        embed = create_base_embed(
            title="🌟 Active Developer Badge",
            description=(
                "**Congratulations!** 🎉\n\n"
                "By running this command, you have officially used a Slash Command on your app!\n\n"
                "**What's Next?**\n"
                "1. **Wait up to 24 Hours**: Discord needs a bit of time to register this activity.\n"
                "2. **Claim Your Badge**: Once the wait is over, click the link below to claim your badge.\n\n"
                "🔗 [**Claim Active Developer Badge**](https://discord.com/developers/active-developer)"
            ),
            color=Config.EMBED_COLOR
        )
        await interaction.response.send_message(embed=embed)


async def setup(bot):
    """Load the cog."""
    await bot.add_cog(Utility(bot))
