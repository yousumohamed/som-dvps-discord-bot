"""
Helper functions and utilities.
"""

import discord
import re
from datetime import timedelta
from typing import Optional


def parse_duration(duration_str: str) -> Optional[timedelta]:
    """
    Parse a duration string into a timedelta object.
    
    Supports formats like:
    - 10s, 10sec, 10seconds
    - 5m, 5min, 5minutes
    - 2h, 2hr, 2hours
    - 1d, 1day, 1days
    - 1w, 1week, 1weeks
    
    Args:
        duration_str: Duration string to parse
    
    Returns:
        timedelta or None if parsing fails
    """
    if not duration_str:
        return None
    
    # Regular expression to match duration
    pattern = r'(\d+)\s*(s|sec|second|seconds|m|min|minute|minutes|h|hr|hour|hours|d|day|days|w|week|weeks)'
    match = re.match(pattern, duration_str.lower().strip())
    
    if not match:
        return None
    
    amount = int(match.group(1))
    unit = match.group(2)
    
    # Convert to seconds
    if unit in ['s', 'sec', 'second', 'seconds']:
        seconds = amount
    elif unit in ['m', 'min', 'minute', 'minutes']:
        seconds = amount * 60
    elif unit in ['h', 'hr', 'hour', 'hours']:
        seconds = amount * 3600
    elif unit in ['d', 'day', 'days']:
        seconds = amount * 86400
    elif unit in ['w', 'week', 'weeks']:
        seconds = amount * 604800
    else:
        return None
    
    return timedelta(seconds=seconds)


def format_duration(duration: timedelta) -> str:
    """
    Format a timedelta into a human-readable string.
    
    Args:
        duration: Timedelta to format
    
    Returns:
        str: Formatted duration
    """
    seconds = int(duration.total_seconds())
    
    if seconds < 60:
        return f"{seconds} second{'s' if seconds != 1 else ''}"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''}"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''}"
    elif seconds < 604800:
        days = seconds // 86400
        return f"{days} day{'s' if days != 1 else ''}"
    else:
        weeks = seconds // 604800
        return f"{weeks} week{'s' if weeks != 1 else ''}"


def get_log_channel(guild: discord.Guild, db) -> Optional[discord.TextChannel]:
    """
    Get the log channel for a guild.
    
    Args:
        guild: The guild
        db: Database instance
    
    Returns:
        discord.TextChannel or None
    """
    settings = db.get_guild_settings(guild.id)
    
    if not settings.log_channel_id:
        return None
    
    return guild.get_channel(settings.log_channel_id)


async def send_log(
    guild: discord.Guild,
    db,
    embed: discord.Embed
) -> bool:
    """
    Send a log message to the guild's log channel.
    
    Args:
        guild: The guild
        db: Database instance
        embed: Embed to send
    
    Returns:
        bool: True if sent successfully, False otherwise
    """
    log_channel = get_log_channel(guild, db)
    
    if not log_channel:
        return False
    
    try:
        await log_channel.send(embed=embed)
        return True
    except:
        return False


def is_url(text: str) -> bool:
    """
    Check if text contains a URL.
    
    Args:
        text: Text to check
    
    Returns:
        bool: True if URL found
    """
    url_pattern = re.compile(
        r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
    )
    return bool(url_pattern.search(text))


def truncate_text(text: str, max_length: int = 1024) -> str:
    """
    Truncate text to a maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
    
    Returns:
        str: Truncated text
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - 3] + "..."


async def get_or_fetch_user(bot: discord.Client, user_id: int) -> Optional[discord.User]:
    """
    Get a user from cache or fetch from API.
    
    Args:
        bot: Bot instance
        user_id: User ID
    
    Returns:
        discord.User or None
    """
    user = bot.get_user(user_id)
    
    if not user:
        try:
            user = await bot.fetch_user(user_id)
        except:
            return None
    
    return user


async def get_or_fetch_member(guild: discord.Guild, user_id: int) -> Optional[discord.Member]:
    """
    Get a member from cache or fetch from API.
    
    Args:
        guild: Guild instance
        user_id: User ID
    
    Returns:
        discord.Member or None
    """
    member = guild.get_member(user_id)
    
    if not member:
        try:
            member = await guild.fetch_member(user_id)
        except:
            return None
    
    return member
