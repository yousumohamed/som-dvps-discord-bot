"""
Permission checks and decorators for commands.
"""

import discord
from discord import app_commands
from discord.ext import commands
from typing import Callable
import functools


def is_moderator():
    """Check if user has moderator permissions."""
    async def predicate(interaction: discord.Interaction) -> bool:
        # Check if user has any of these permissions
        if not isinstance(interaction.user, discord.Member):
            return False
        
        return (
            interaction.user.guild_permissions.kick_members or
            interaction.user.guild_permissions.ban_members or
            interaction.user.guild_permissions.manage_messages or
            interaction.user.guild_permissions.moderate_members
        )
    
    return app_commands.check(predicate)


def is_admin():
    """Check if user has administrator permissions."""
    async def predicate(interaction: discord.Interaction) -> bool:
        if not isinstance(interaction.user, discord.Member):
            return False
        
        return (
            interaction.user.guild_permissions.administrator or
            interaction.user.guild_permissions.manage_guild
        )
    
    return app_commands.check(predicate)


def bot_has_permissions(**perms):
    """Check if bot has required permissions."""
    async def predicate(interaction: discord.Interaction) -> bool:
        if not interaction.guild:
            return False
        
        bot_perms = interaction.guild.me.guild_permissions
        
        for perm, value in perms.items():
            if getattr(bot_perms, perm) != value:
                return False
        
        return True
    
    return app_commands.check(predicate)


def check_hierarchy(member: discord.Member, target: discord.Member) -> bool:
    """
    Check if member can perform action on target based on role hierarchy.
    
    Args:
        member: The member performing the action
        target: The target member
    
    Returns:
        bool: True if action is allowed, False otherwise
    """
    # Owner can do anything
    if member.guild.owner_id == member.id:
        return True
    
    # Can't target yourself
    if member.id == target.id:
        return False
    
    # Can't target the owner
    if target.guild.owner_id == target.id:
        return False
    
    # Check role hierarchy
    return member.top_role > target.top_role


def check_bot_hierarchy(bot_member: discord.Member, target: discord.Member) -> bool:
    """
    Check if bot can perform action on target based on role hierarchy.
    
    Args:
        bot_member: The bot's member object
        target: The target member
    
    Returns:
        bool: True if action is allowed, False otherwise
    """
    # Can't target the owner
    if target.guild.owner_id == target.id:
        return False
    
    # Check role hierarchy
    return bot_member.top_role > target.top_role


async def send_error_embed(interaction: discord.Interaction, message: str):
    """Send an error embed."""
    embed = discord.Embed(
        title="❌ Error",
        description=message,
        color=discord.Color.red()
    )
    
    if interaction.response.is_done():
        await interaction.followup.send(embed=embed, ephemeral=True)
    else:
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def send_success_embed(interaction: discord.Interaction, message: str):
    """Send a success embed."""
    embed = discord.Embed(
        title="✅ Success",
        description=message,
        color=discord.Color.green()
    )
    
    if interaction.response.is_done():
        await interaction.followup.send(embed=embed, ephemeral=True)
    else:
        await interaction.response.send_message(embed=embed, ephemeral=True)


def is_command_enabled():
    """Check if the command is enabled in the guild."""
    async def predicate(interaction: discord.Interaction) -> bool:
        if not interaction.guild:
            return True
        
        # Get database instance
        from bot.database import db
        
        # Get command name (base command name)
        command_name = interaction.command.name
        
        # Check if enabled
        if not db.is_command_enabled(interaction.guild.id, command_name):
            await send_error_embed(interaction, f"The `/{command_name}` command is disabled in this server.")
            return False
            
        return True
    
    return app_commands.check(predicate)
