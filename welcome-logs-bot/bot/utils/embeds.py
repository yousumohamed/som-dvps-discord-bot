"""
Embed templates for consistent formatting.
"""

import discord
import logging
from datetime import datetime
from bot.config import Config

logger = logging.getLogger(__name__)


def create_base_embed(title: str = None, description: str = None, color: int = None) -> discord.Embed:
    """
    Create a base embed with consistent styling.
    
    Args:
        title: Embed title
        description: Embed description
        color: Embed color (defaults to config color)
    
    Returns:
        discord.Embed: Configured embed
    """
    embed = discord.Embed(
        title=title,
        description=description,
        color=color or Config.EMBED_COLOR,
        timestamp=datetime.utcnow()
    )
    return embed


def create_error_embed(description: str, title: str = "❌ Error") -> discord.Embed:
    """
    Create a standardized error embed.
    """
    return create_base_embed(
        title=title,
        description=description,
        color=discord.Color.red()
    )


def create_success_embed(description: str = None, title: str = "✅ Success") -> discord.Embed:
    """
    Create a standardized success embed.
    """
    return create_base_embed(
        title=title,
        description=description,
        color=discord.Color.green()
    )


def create_moderation_log_embed(
    action: str,
    moderator: discord.Member,
    target: discord.Member | discord.User,
    reason: str = None,
    duration: str = None
) -> discord.Embed:
    """
    Create a moderation log embed.
    
    Args:
        action: The moderation action (ban, kick, mute, etc.)
        moderator: The moderator who performed the action
        target: The target user
        reason: Reason for the action
        duration: Duration (for temporary actions)
    
    Returns:
        discord.Embed: Moderation log embed
    """
    # Action emojis
    action_emojis = {
        'ban': '🔨',
        'kick': '👢',
        'mute': '🔇',
        'unmute': '🔊',
        'warn': '⚠️',
        'lock': '🔒',
        'unlock': '🔓',
        'clear': '🗑️'
    }
    
    emoji = action_emojis.get(action.lower(), '📝')
    
    embed = create_base_embed(
        title=f"{emoji} {action.capitalize()}",
        color=discord.Color.orange()
    )
    
    embed.add_field(name="User", value=f"{target.mention} ({target.id})", inline=True)
    embed.add_field(name="Moderator", value=f"{moderator.mention}", inline=True)
    
    if duration:
        embed.add_field(name="Duration", value=duration, inline=True)
    
    if reason:
        embed.add_field(name="Reason", value=reason, inline=False)
    else:
        embed.add_field(name="Reason", value="No reason provided", inline=False)
    
    if hasattr(target, 'avatar') and target.avatar:
        embed.set_thumbnail(url=target.avatar.url)
    
    return embed


def create_welcome_embed(
    member: discord.Member,
    custom_message: str = None,
    image_url: str = None,
    color: int = None
) -> discord.Embed:
    """
    Create a welcome embed for new members.
    
    Args:
        member: The member who joined
        custom_message: Custom welcome message (supports {user}, {server}, {mention}, <#channel_id>, <:emoji:id>)
        image_url: Custom image URL for large banner at the bottom of embed
        color: Embed color int
    
    Returns:
        discord.Embed: Welcome embed with user's avatar as thumbnail
    """
    # Process custom message with placeholders
    if custom_message:
        # Replace placeholders
        message = custom_message.replace("{user}", member.mention)
        message = message.replace("{mention}", member.mention)
        message = message.replace("{server}", member.guild.name)
        message = message.replace("{guild}", member.guild.name)
        message = message.replace("{member_count}", str(member.guild.member_count))
        # Channel mentions <#123456> and emoji <:name:123456> are already in Discord format
    else:
        message = f"Welcome {member.mention}! We're glad to have you here."
    
    embed = create_base_embed(
        title=f"👋 Welcome to {member.guild.name}!",
        description=message,
        color=color or discord.Color.green()
    )
    
    embed.add_field(
        name="Member Count",
        value=f"You are member #{member.guild.member_count}",
        inline=True
    )
    
    embed.add_field(
        name="Account Created",
        value=discord.utils.format_dt(member.created_at, style='R'),
        inline=True
    )
    
    
    # Always use member's avatar for thumbnail (top-right of embed)
    if member.avatar:
        embed.set_thumbnail(url=member.avatar.url)
    else:
        # Fallback to default Discord avatar if user has no custom avatar
        embed.set_thumbnail(url=member.display_avatar.url)

    # Use custom image for the large banner (bottom of embed)
    # Validate URL — empty string, spaces, or non-http values cause Discord 400
    if image_url and isinstance(image_url, str):
        image_url = image_url.strip()
        # Only set if it's a valid-looking URL (no spaces or control chars)
        if (image_url.startswith(("http://", "https://"))
                and ' ' not in image_url
                and '\n' not in image_url
                and '\r' not in image_url):
            embed.set_image(url=image_url)
        else:
            logger.warning(f"Skipping invalid welcome_image_url: {repr(image_url)}")
    
    embed.set_footer(text=f"ID: {member.id}")
    
    return embed


def create_warning_embed(warnings: list, user: discord.Member | discord.User) -> discord.Embed:
    """
    Create an embed showing user warnings.
    
    Args:
        warnings: List of warning objects
        user: The user
    
    Returns:
        discord.Embed: Warnings embed
    """
    embed = create_base_embed(
        title=f"⚠️ Warnings for {user.name}",
        description=f"Total warnings: **{len(warnings)}**",
        color=discord.Color.orange()
    )
    
    if warnings:
        for i, warning in enumerate(warnings[:10], 1):  # Show max 10 warnings
            moderator_id = warning.moderator_id
            reason = warning.reason
            timestamp = discord.utils.format_dt(warning.created_at, style='R')
            
            embed.add_field(
                name=f"Warning #{i}",
                value=f"**Moderator:** <@{moderator_id}>\n**Reason:** {reason}\n**Date:** {timestamp}",
                inline=False
            )
        
        if len(warnings) > 10:
            embed.set_footer(text=f"Showing 10 of {len(warnings)} warnings")
    else:
        embed.description = "This user has no warnings."
    
    if hasattr(user, 'avatar') and user.avatar:
        embed.set_thumbnail(url=user.avatar.url)
    
    return embed


def create_help_embed(category: str = None) -> discord.Embed:
    """
    Create a help embed.
    
    Args:
        category: Command category to show
    
    Returns:
        discord.Embed: Help embed
    """
    if not category:
        embed = create_base_embed(
            title="📚 Bot Commands",
            description="Here are all available command categories. Use `/help <category>` for more details."
        )
        
        embed.add_field(
            name="🛡️ Moderation",
            value="Commands for moderating your server",
            inline=False
        )
        
        embed.add_field(
            name="👋 Welcome",
            value="Configure welcome messages and auto-roles",
            inline=False
        )
        
        embed.add_field(
            name="⚙️ Admin",
            value="Server configuration and settings",
            inline=False
        )
        
        embed.add_field(
            name="🔧 Utility",
            value="Helpful utility commands",
            inline=False
        )
        
    else:
        embed = create_base_embed(
            title=f"📚 {category.capitalize()} Commands"
        )
    
    return embed


def create_stats_embed(guild: discord.Guild) -> discord.Embed:
    """
    Create a server statistics embed.
    
    Args:
        guild: The guild
    
    Returns:
        discord.Embed: Stats embed
    """
    embed = create_base_embed(
        title=f"📊 {guild.name} Statistics",
        color=Config.EMBED_COLOR
    )
    
    # Member stats
    total_members = guild.member_count
    bots = len([m for m in guild.members if m.bot])
    humans = total_members - bots
    
    embed.add_field(name="👥 Total Members", value=str(total_members), inline=True)
    embed.add_field(name="🧑 Humans", value=str(humans), inline=True)
    embed.add_field(name="🤖 Bots", value=str(bots), inline=True)
    
    # Channel stats
    text_channels = len(guild.text_channels)
    voice_channels = len(guild.voice_channels)
    categories = len(guild.categories)
    
    embed.add_field(name="💬 Text Channels", value=str(text_channels), inline=True)
    embed.add_field(name="🔊 Voice Channels", value=str(voice_channels), inline=True)
    embed.add_field(name="📁 Categories", value=str(categories), inline=True)
    
    # Other stats
    embed.add_field(name="😀 Emojis", value=str(len(guild.emojis)), inline=True)
    embed.add_field(name="🎭 Roles", value=str(len(guild.roles)), inline=True)
    embed.add_field(name="🚀 Boost Level", value=str(guild.premium_tier), inline=True)
    
    # Server info
    embed.add_field(
        name="📅 Created",
        value=discord.utils.format_dt(guild.created_at, style='R'),
        inline=True
    )
    
    if guild.owner:
        embed.add_field(name="👑 Owner", value=guild.owner.mention, inline=True)
    
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)
    
    return embed
