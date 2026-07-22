"""
Audit logs cog for tracking server events (message edits/deletes, channel/role changes, member updates, voice updates).
"""

import discord
from discord.ext import commands
import logging
from datetime import datetime

from bot.utils.helpers import send_log, truncate_text
from bot.utils.embeds import create_base_embed

logger = logging.getLogger(__name__)


class AuditLogs(commands.Cog):
    """Event listeners for comprehensive server audit logging."""

    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    # --- MESSAGE EVENTS ---

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        """Log deleted messages."""
        if not message.guild or message.author.bot:
            return

        try:
            embed = create_base_embed(
                title="🗑️ Message Deleted",
                color=discord.Color.red()
            )
            embed.set_author(name=str(message.author), icon_url=message.author.display_avatar.url)
            embed.add_field(name="Author", value=f"{message.author.mention} (`{message.author.id}`)", inline=True)
            embed.add_field(name="Channel", value=message.channel.mention, inline=True)
            
            content = truncate_text(message.content, 1024) if message.content else "*(No text content)*"
            embed.add_field(name="Content", value=content, inline=False)

            if message.attachments:
                att_names = [a.filename for a in message.attachments]
                embed.add_field(name="Attachments", value=", ".join(att_names), inline=False)

            embed.set_footer(text=f"Message ID: {message.id}")
            await send_log(message.guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_message_delete: {e}")

    @commands.Cog.listener()
    async def on_bulk_message_delete(self, messages: list[discord.Message]):
        """Log bulk deleted messages."""
        if not messages:
            return
        guild = messages[0].guild
        if not guild:
            return

        try:
            channel = messages[0].channel
            embed = create_base_embed(
                title="🗑️ Bulk Messages Deleted",
                description=f"**{len(messages)}** messages were deleted in {channel.mention}",
                color=discord.Color.dark_red()
            )
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_bulk_message_delete: {e}")

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        """Log message edits."""
        if not before.guild or before.author.bot:
            return
        if before.content == after.content:
            return

        try:
            embed = create_base_embed(
                title="✏️ Message Edited",
                color=discord.Color.gold()
            )
            embed.set_author(name=str(after.author), icon_url=after.author.display_avatar.url)
            embed.add_field(name="Author", value=f"{after.author.mention} (`{after.author.id}`)", inline=True)
            embed.add_field(name="Channel", value=after.channel.mention, inline=True)
            
            before_text = truncate_text(before.content, 1024) if before.content else "*(Empty)*"
            after_text = truncate_text(after.content, 1024) if after.content else "*(Empty)*"

            embed.add_field(name="Before", value=before_text, inline=False)
            embed.add_field(name="After", value=after_text, inline=False)
            embed.add_field(name="Jump Link", value=f"[Go to Message]({after.jump_url})", inline=False)

            embed.set_footer(text=f"Message ID: {after.id}")
            await send_log(after.guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_message_edit: {e}")

    # --- CHANNEL EVENTS ---

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel):
        """Log channel creation."""
        try:
            guild = channel.guild
            embed = create_base_embed(
                title="📁 Channel Created",
                color=discord.Color.green()
            )
            embed.add_field(name="Channel", value=channel.mention, inline=True)
            embed.add_field(name="Type", value=str(channel.type).title(), inline=True)
            if getattr(channel, 'category', None):
                embed.add_field(name="Category", value=channel.category.name, inline=True)

            embed.set_footer(text=f"Channel ID: {channel.id}")
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_guild_channel_create: {e}")

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel):
        """Log channel deletion."""
        try:
            guild = channel.guild
            embed = create_base_embed(
                title="🗑️ Channel Deleted",
                color=discord.Color.red()
            )
            embed.add_field(name="Name", value=f"#{channel.name}", inline=True)
            embed.add_field(name="Type", value=str(channel.type).title(), inline=True)
            if getattr(channel, 'category', None):
                embed.add_field(name="Category", value=channel.category.name, inline=True)

            embed.set_footer(text=f"Channel ID: {channel.id}")
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_guild_channel_delete: {e}")

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before: discord.abc.GuildChannel, after: discord.abc.GuildChannel):
        """Log channel updates."""
        try:
            guild = after.guild
            changes = []
            if before.name != after.name:
                changes.append(f"**Name:** `{before.name}` ➔ `{after.name}`")
            if getattr(before, 'topic', None) != getattr(after, 'topic', None):
                changes.append(f"**Topic:** `{before.topic or 'None'}` ➔ `{after.topic or 'None'}`")
            if getattr(before, 'slowmode_delay', None) != getattr(after, 'slowmode_delay', None):
                changes.append(f"**Slowmode:** `{before.slowmode_delay}s` ➔ `{after.slowmode_delay}s`")

            if not changes:
                return

            embed = create_base_embed(
                title="⚙️ Channel Updated",
                color=discord.Color.blue()
            )
            embed.add_field(name="Channel", value=after.mention, inline=True)
            embed.add_field(name="Changes", value="\n".join(changes), inline=False)
            embed.set_footer(text=f"Channel ID: {after.id}")
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_guild_channel_update: {e}")

    # --- ROLE EVENTS ---

    @commands.Cog.listener()
    async def on_guild_role_create(self, role: discord.Role):
        """Log role creation."""
        try:
            guild = role.guild
            embed = create_base_embed(
                title="🎭 Role Created",
                color=discord.Color.green()
            )
            embed.add_field(name="Role", value=role.mention, inline=True)
            embed.add_field(name="Color", value=str(role.color), inline=True)
            embed.add_field(name="Hoisted", value="Yes" if role.hoist else "No", inline=True)
            embed.set_footer(text=f"Role ID: {role.id}")
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_guild_role_create: {e}")

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: discord.Role):
        """Log role deletion."""
        try:
            guild = role.guild
            embed = create_base_embed(
                title="🗑️ Role Deleted",
                color=discord.Color.red()
            )
            embed.add_field(name="Role Name", value=f"@{role.name}", inline=True)
            embed.set_footer(text=f"Role ID: {role.id}")
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_guild_role_delete: {e}")

    @commands.Cog.listener()
    async def on_guild_role_update(self, before: discord.Role, after: discord.Role):
        """Log role updates."""
        try:
            guild = after.guild
            changes = []
            if before.name != after.name:
                changes.append(f"**Name:** `{before.name}` ➔ `{after.name}`")
            if before.color != after.color:
                changes.append(f"**Color:** `{before.color}` ➔ `{after.color}`")
            if before.hoist != after.hoist:
                changes.append(f"**Displayed Separately:** `{before.hoist}` ➔ `{after.hoist}`")
            if before.mentionable != after.mentionable:
                changes.append(f"**Mentionable:** `{before.mentionable}` ➔ `{after.mentionable}`")

            if not changes:
                return

            embed = create_base_embed(
                title="🎭 Role Updated",
                color=discord.Color.blue()
            )
            embed.add_field(name="Role", value=after.mention, inline=True)
            embed.add_field(name="Changes", value="\n".join(changes), inline=False)
            embed.set_footer(text=f"Role ID: {after.id}")
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_guild_role_update: {e}")

    # --- MEMBER EVENTS ---

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        """Log member updates (nickname, roles, timeouts)."""
        try:
            guild = after.guild
            changes = []

            if before.nick != after.nick:
                changes.append(f"**Nickname:** `{before.nick or 'None'}` ➔ `{after.nick or 'None'}`")

            before_roles = set(before.roles)
            after_roles = set(after.roles)
            added_roles = after_roles - before_roles
            removed_roles = before_roles - after_roles

            if added_roles:
                changes.append(f"**Roles Added:** " + ", ".join(r.mention for r in added_roles))
            if removed_roles:
                changes.append(f"**Roles Removed:** " + ", ".join(r.mention for r in removed_roles))

            if before.timed_out_until != after.timed_out_until:
                if after.is_timed_out():
                    changes.append(f"**Timed out until:** <t:{int(after.timed_out_until.timestamp())}:F>")
                else:
                    changes.append("**Timeout removed**")

            if not changes:
                return

            embed = create_base_embed(
                title="👤 Member Updated",
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=after.display_avatar.url)
            embed.add_field(name="Member", value=f"{after.mention} (`{after.id}`)", inline=True)
            embed.add_field(name="Changes", value="\n".join(changes), inline=False)
            embed.set_footer(text=f"User ID: {after.id}")
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_member_update: {e}")

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User | discord.Member):
        """Log member bans."""
        try:
            embed = create_base_embed(
                title="🔨 Member Banned",
                color=discord.Color.dark_red()
            )
            embed.add_field(name="User", value=f"{user.mention} (`{user.name}`)", inline=True)
            embed.add_field(name="User ID", value=str(user.id), inline=True)
            if hasattr(user, 'display_avatar'):
                embed.set_thumbnail(url=user.display_avatar.url)
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_member_ban: {e}")

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User):
        """Log member unbans."""
        try:
            embed = create_base_embed(
                title="🔓 Member Unbanned",
                color=discord.Color.green()
            )
            embed.add_field(name="User", value=f"{user.name} (`{user.id}`)", inline=True)
            await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_member_unban: {e}")

    # --- VOICE EVENTS ---

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        """Log voice channel joins, leaves, and moves."""
        try:
            guild = member.guild

            if before.channel != after.channel:
                if before.channel is None and after.channel is not None:
                    # Joined voice channel
                    embed = create_base_embed(title="🔊 Joined Voice Channel", color=discord.Color.purple())
                    embed.add_field(name="Member", value=f"{member.mention} (`{member.id}`)", inline=True)
                    embed.add_field(name="Channel", value=after.channel.mention, inline=True)
                    await send_log(guild, self.db, embed)

                elif before.channel is not None and after.channel is None:
                    # Left voice channel
                    embed = create_base_embed(title="🔇 Left Voice Channel", color=discord.Color.purple())
                    embed.add_field(name="Member", value=f"{member.mention} (`{member.id}`)", inline=True)
                    embed.add_field(name="Channel", value=f"#{before.channel.name}", inline=True)
                    await send_log(guild, self.db, embed)

                elif before.channel is not None and after.channel is not None:
                    # Switched voice channel
                    embed = create_base_embed(title="🔀 Switched Voice Channel", color=discord.Color.purple())
                    embed.add_field(name="Member", value=f"{member.mention} (`{member.id}`)", inline=True)
                    embed.add_field(name="From", value=f"#{before.channel.name}", inline=True)
                    embed.add_field(name="To", value=after.channel.mention, inline=True)
                    await send_log(guild, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_voice_state_update: {e}")

    # --- GUILD EVENTS ---

    @commands.Cog.listener()
    async def on_guild_update(self, before: discord.Guild, after: discord.Guild):
        """Log server settings updates."""
        try:
            changes = []
            if before.name != after.name:
                changes.append(f"**Name:** `{before.name}` ➔ `{after.name}`")
            if before.icon != after.icon:
                changes.append("**Server Icon Changed**")
            if before.owner != after.owner:
                changes.append(f"**Owner:** {before.owner.mention} ➔ {after.owner.mention}")

            if not changes:
                return

            embed = create_base_embed(
                title="🏰 Server Updated",
                color=discord.Color.gold()
            )
            embed.add_field(name="Changes", value="\n".join(changes), inline=False)
            await send_log(after, self.db, embed)
        except Exception as e:
            logger.error(f"Error in audit log on_guild_update: {e}")


async def setup(bot):
    """Load the cog."""
    await bot.add_cog(AuditLogs(bot))
