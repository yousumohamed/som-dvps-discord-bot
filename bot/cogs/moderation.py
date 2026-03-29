"""
Moderation cog with all moderation commands.
Includes ban, kick, mute, warn, and more.
"""

import discord
from discord import app_commands
from discord.ext import commands
from datetime import timedelta
import logging

from bot.utils.checks import is_moderator, check_hierarchy, check_bot_hierarchy, send_error_embed, send_success_embed, is_command_enabled
from bot.utils.embeds import create_moderation_log_embed, create_warning_embed
from bot.utils.helpers import parse_duration, format_duration, send_log

logger = logging.getLogger(__name__)


class Moderation(commands.Cog):
    """Moderation commands for server management."""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
    
    @app_commands.command(name="ban", description="Ban a user from the server")
    @app_commands.describe(
        user="The user to ban",
        reason="Reason for the ban",
        delete_messages="Delete messages from the last N days (0-7)"
    )
    @is_moderator()
    @is_command_enabled()
    async def ban(
        self,
        interaction: discord.Interaction,
        user: discord.User,
        reason: str = "No reason provided",
        delete_messages: app_commands.Range[int, 0, 7] = 0
    ):
        """Ban a user from the server."""
        guild = interaction.guild
        moderator = interaction.user
        
        # Check if user is in the server
        target = guild.get_member(user.id)
        
        if target:
            # Check hierarchy
            if not check_hierarchy(moderator, target):
                await send_error_embed(interaction, "You cannot ban this user due to role hierarchy.")
                return
            
            if not check_bot_hierarchy(guild.me, target):
                await send_error_embed(interaction, "I cannot ban this user due to role hierarchy.")
                return
        
        try:
            # Ban the user
            await guild.ban(
                user,
                reason=f"{moderator} ({moderator.id}): {reason}",
                delete_message_days=delete_messages
            )
            
            # Log to database
            self.db.log_moderation_action(
                guild_id=guild.id,
                user_id=user.id,
                moderator_id=moderator.id,
                action_type="ban",
                reason=reason
            )
            
            # Send success message
            await send_success_embed(
                interaction,
                f"Successfully banned {user.mention} ({user.id})\n**Reason:** {reason}"
            )
            
            # Send to log channel
            log_embed = create_moderation_log_embed(
                action="ban",
                moderator=moderator,
                target=user,
                reason=reason
            )
            await send_log(guild, self.db, log_embed)
            
            logger.info(f"User {user.id} banned from {guild.id} by {moderator.id}")
            
        except discord.Forbidden:
            await send_error_embed(interaction, "I don't have permission to ban this user.")
        except Exception as e:
            logger.error(f"Error banning user: {e}")
            await send_error_embed(interaction, "An error occurred while banning the user.")
    
    @app_commands.command(name="kick", description="Kick a user from the server")
    @app_commands.describe(
        user="The user to kick",
        reason="Reason for the kick"
    )
    @is_moderator()
    @is_command_enabled()
    async def kick(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        reason: str = "No reason provided"
    ):
        """Kick a user from the server."""
        guild = interaction.guild
        moderator = interaction.user
        
        # Check hierarchy
        if not check_hierarchy(moderator, user):
            await send_error_embed(interaction, "You cannot kick this user due to role hierarchy.")
            return
        
        if not check_bot_hierarchy(guild.me, user):
            await send_error_embed(interaction, "I cannot kick this user due to role hierarchy.")
            return
        
        try:
            # Kick the user
            await guild.kick(user, reason=f"{moderator} ({moderator.id}): {reason}")
            
            # Log to database
            self.db.log_moderation_action(
                guild_id=guild.id,
                user_id=user.id,
                moderator_id=moderator.id,
                action_type="kick",
                reason=reason
            )
            
            # Send success message
            await send_success_embed(
                interaction,
                f"Successfully kicked {user.mention} ({user.id})\n**Reason:** {reason}"
            )
            
            # Send to log channel
            log_embed = create_moderation_log_embed(
                action="kick",
                moderator=moderator,
                target=user,
                reason=reason
            )
            await send_log(guild, self.db, log_embed)
            
            logger.info(f"User {user.id} kicked from {guild.id} by {moderator.id}")
            
        except discord.Forbidden:
            await send_error_embed(interaction, "I don't have permission to kick this user.")
        except Exception as e:
            logger.error(f"Error kicking user: {e}")
            await send_error_embed(interaction, "An error occurred while kicking the user.")
    
    @app_commands.command(name="mute", description="Timeout a user (mute them)")
    @app_commands.describe(
        user="The user to mute",
        duration="Duration (e.g., 10m, 1h, 1d)",
        reason="Reason for the mute"
    )
    @is_moderator()
    @is_command_enabled()
    async def mute(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        duration: str,
        reason: str = "No reason provided"
    ):
        """Mute a user using Discord's timeout feature."""
        guild = interaction.guild
        moderator = interaction.user
        
        # Parse duration
        duration_delta = parse_duration(duration)
        
        if not duration_delta:
            await send_error_embed(
                interaction,
                "Invalid duration format. Use formats like: 10m, 1h, 2d, 1w"
            )
            return
        
        # Discord timeout max is 28 days
        if duration_delta > timedelta(days=28):
            await send_error_embed(interaction, "Maximum timeout duration is 28 days.")
            return
        
        # Check hierarchy
        if not check_hierarchy(moderator, user):
            await send_error_embed(interaction, "You cannot mute this user due to role hierarchy.")
            return
        
        if not check_bot_hierarchy(guild.me, user):
            await send_error_embed(interaction, "I cannot mute this user due to role hierarchy.")
            return
        
        try:
            # Timeout the user
            await user.timeout(duration_delta, reason=f"{moderator} ({moderator.id}): {reason}")
            
            # Log to database
            self.db.log_moderation_action(
                guild_id=guild.id,
                user_id=user.id,
                moderator_id=moderator.id,
                action_type="mute",
                reason=reason,
                duration=format_duration(duration_delta)
            )
            
            # Send success message
            await send_success_embed(
                interaction,
                f"Successfully muted {user.mention} for {format_duration(duration_delta)}\n**Reason:** {reason}"
            )
            
            # Send to log channel
            log_embed = create_moderation_log_embed(
                action="mute",
                moderator=moderator,
                target=user,
                reason=reason,
                duration=format_duration(duration_delta)
            )
            await send_log(guild, self.db, log_embed)
            
            logger.info(f"User {user.id} muted in {guild.id} by {moderator.id} for {duration}")
            
        except discord.Forbidden:
            await send_error_embed(interaction, "I don't have permission to timeout this user.")
        except Exception as e:
            logger.error(f"Error muting user: {e}")
            await send_error_embed(interaction, "An error occurred while muting the user.")
    
    @app_commands.command(name="unmute", description="Remove timeout from a user")
    @app_commands.describe(
        user="The user to unmute"
    )
    @is_moderator()
    @is_command_enabled()
    async def unmute(
        self,
        interaction: discord.Interaction,
        user: discord.Member
    ):
        """Remove timeout from a user."""
        guild = interaction.guild
        moderator = interaction.user
        
        if not user.is_timed_out():
            await send_error_embed(interaction, "This user is not muted.")
            return
        
        try:
            # Remove timeout
            await user.timeout(None, reason=f"Unmuted by {moderator} ({moderator.id})")
            
            # Log to database
            self.db.log_moderation_action(
                guild_id=guild.id,
                user_id=user.id,
                moderator_id=moderator.id,
                action_type="unmute"
            )
            
            # Send success message
            await send_success_embed(
                interaction,
                f"Successfully unmuted {user.mention}"
            )
            
            # Send to log channel
            log_embed = create_moderation_log_embed(
                action="unmute",
                moderator=moderator,
                target=user
            )
            await send_log(guild, self.db, log_embed)
            
            logger.info(f"User {user.id} unmuted in {guild.id} by {moderator.id}")
            
        except discord.Forbidden:
            await send_error_embed(interaction, "I don't have permission to remove timeout from this user.")
        except Exception as e:
            logger.error(f"Error unmuting user: {e}")
            await send_error_embed(interaction, "An error occurred while unmuting the user.")
    
    @app_commands.command(name="warn", description="Warn a user")
    @app_commands.describe(
        user="The user to warn",
        reason="Reason for the warning"
    )
    @is_moderator()
    @is_command_enabled()
    async def warn(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        reason: str
    ):
        """Warn a user."""
        guild = interaction.guild
        moderator = interaction.user
        
        # Add warning to database
        self.db.add_warning(
            guild_id=guild.id,
            user_id=user.id,
            moderator_id=moderator.id,
            reason=reason
        )
        
        # Log to database
        self.db.log_moderation_action(
            guild_id=guild.id,
            user_id=user.id,
            moderator_id=moderator.id,
            action_type="warn",
            reason=reason
        )
        
        # Get total warnings
        warnings = self.db.get_warnings(guild.id, user.id)
        
        # Send success message
        await send_success_embed(
            interaction,
            f"Successfully warned {user.mention}\n**Reason:** {reason}\n**Total warnings:** {len(warnings)}"
        )
        
        # Send to log channel
        log_embed = create_moderation_log_embed(
            action="warn",
            moderator=moderator,
            target=user,
            reason=reason
        )
        log_embed.add_field(name="Total Warnings", value=str(len(warnings)), inline=False)
        await send_log(guild, self.db, log_embed)
        
        # Try to DM the user
        try:
            dm_embed = discord.Embed(
                title="⚠️ Warning",
                description=f"You have been warned in **{guild.name}**",
                color=discord.Color.orange()
            )
            dm_embed.add_field(name="Reason", value=reason, inline=False)
            dm_embed.add_field(name="Total Warnings", value=str(len(warnings)), inline=False)
            await user.send(embed=dm_embed)
        except:
            pass  # User has DMs disabled
        
        logger.info(f"User {user.id} warned in {guild.id} by {moderator.id}")
    
    @app_commands.command(name="warnings", description="View warnings for a user")
    @app_commands.describe(
        user="The user to check warnings for"
    )
    @is_moderator()
    @is_command_enabled()
    async def warnings(
        self,
        interaction: discord.Interaction,
        user: discord.Member
    ):
        """View all warnings for a user."""
        guild = interaction.guild
        
        # Get warnings
        warnings = self.db.get_warnings(guild.id, user.id)
        
        # Create embed
        embed = create_warning_embed(warnings, user)
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="clear", description="Bulk delete messages")
    @app_commands.describe(
        amount="Number of messages to delete (1-100)"
    )
    @is_moderator()
    @is_command_enabled()
    async def clear(
        self,
        interaction: discord.Interaction,
        amount: app_commands.Range[int, 1, 100]
    ):
        """Bulk delete messages."""
        guild = interaction.guild
        moderator = interaction.user
        channel = interaction.channel
        
        # Defer immediately — purge can take > 3 seconds for large amounts,
        # which causes the interaction to expire before we can respond.
        await interaction.response.defer(ephemeral=True)

        try:
            # Delete messages
            deleted = await channel.purge(limit=amount)
            
            # Log to database
            self.db.log_moderation_action(
                guild_id=guild.id,
                user_id=moderator.id,
                moderator_id=moderator.id,
                action_type="clear",
                reason=f"Cleared {len(deleted)} messages"
            )
            
            # Send success message via followup (interaction was already deferred)
            await interaction.followup.send(
                f"✅ Successfully deleted {len(deleted)} message(s).",
                ephemeral=True
            )
            
            # Send to log channel
            log_embed = create_moderation_log_embed(
                action="clear",
                moderator=moderator,
                target=moderator,
                reason=f"Cleared {len(deleted)} messages in {channel.mention}"
            )
            await send_log(guild, self.db, log_embed)
            
            logger.info(f"{len(deleted)} messages cleared in {channel.id} by {moderator.id}")
            
        except discord.Forbidden:
            try:
                await interaction.followup.send("❌ I don't have permission to delete messages.", ephemeral=True)
            except Exception:
                pass
        except Exception as e:
            logger.error(f"Error clearing messages: {e}")
            try:
                await interaction.followup.send("❌ An error occurred while deleting messages.", ephemeral=True)
            except Exception:
                pass
    
    @app_commands.command(name="lock", description="Lock a channel")
    @app_commands.describe(
        channel="The channel to lock (defaults to current channel)"
    )
    @is_moderator()
    @is_command_enabled()
    async def lock(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel = None
    ):
        """Lock a channel."""
        guild = interaction.guild
        moderator = interaction.user
        target_channel = channel or interaction.channel
        
        try:
            # Lock the channel
            await target_channel.set_permissions(
                guild.default_role,
                send_messages=False,
                reason=f"Locked by {moderator} ({moderator.id})"
            )
            
            # Log to database
            self.db.log_moderation_action(
                guild_id=guild.id,
                user_id=moderator.id,
                moderator_id=moderator.id,
                action_type="lock",
                reason=f"Locked {target_channel.mention}"
            )
            
            # Send success message
            await send_success_embed(
                interaction,
                f"🔒 Successfully locked {target_channel.mention}"
            )
            
            # Send to log channel
            log_embed = create_moderation_log_embed(
                action="lock",
                moderator=moderator,
                target=moderator,
                reason=f"Locked {target_channel.mention}"
            )
            await send_log(guild, self.db, log_embed)
            
            logger.info(f"Channel {target_channel.id} locked in {guild.id} by {moderator.id}")
            
        except discord.Forbidden:
            await send_error_embed(interaction, "I don't have permission to manage this channel.")
        except Exception as e:
            logger.error(f"Error locking channel: {e}")
            await send_error_embed(interaction, "An error occurred while locking the channel.")
    
    @app_commands.command(name="unlock", description="Unlock a channel")
    @app_commands.describe(
        channel="The channel to unlock (defaults to current channel)"
    )
    @is_moderator()
    @is_command_enabled()
    async def unlock(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel = None
    ):
        """Unlock a channel."""
        guild = interaction.guild
        moderator = interaction.user
        target_channel = channel or interaction.channel
        
        try:
            # Unlock the channel
            await target_channel.set_permissions(
                guild.default_role,
                send_messages=None,
                reason=f"Unlocked by {moderator} ({moderator.id})"
            )
            
            # Log to database
            self.db.log_moderation_action(
                guild_id=guild.id,
                user_id=moderator.id,
                moderator_id=moderator.id,
                action_type="unlock",
                reason=f"Unlocked {target_channel.mention}"
            )
            
            # Send success message
            await send_success_embed(
                interaction,
                f"🔓 Successfully unlocked {target_channel.mention}"
            )
            
            # Send to log channel
            log_embed = create_moderation_log_embed(
                action="unlock",
                moderator=moderator,
                target=moderator,
                reason=f"Unlocked {target_channel.mention}"
            )
            await send_log(guild, self.db, log_embed)
            
            logger.info(f"Channel {target_channel.id} unlocked in {guild.id} by {moderator.id}")
            
        except discord.Forbidden:
            await send_error_embed(interaction, "I don't have permission to manage this channel.")
        except Exception as e:
            logger.error(f"Error unlocking channel: {e}")
            await send_error_embed(interaction, "An error occurred while unlocking the channel.")


async def setup(bot):
    """Load the cog."""
    await bot.add_cog(Moderation(bot))
