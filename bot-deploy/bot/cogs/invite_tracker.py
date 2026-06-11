"""Discord invite tracking event listeners."""

import logging

import discord
from discord.ext import commands

from services.invite_service import invite_service


logger = logging.getLogger(__name__)


class InviteTracker(commands.Cog):
    """Tracks invite cache changes and member joins/leaves."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.service = invite_service

    async def cog_load(self):
        await self.service.create_tables()

    @commands.Cog.listener()
    async def on_ready(self):
        logger.info("Caching invites for %s guild(s)", len(self.bot.guilds))
        for guild in self.bot.guilds:
            await self.service.cache_guild_invites(guild)
        logger.info("Invite cache is ready")

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        invite = await self.service.detect_used_invite(member.guild)
        inviter = invite.inviter if invite else None
        invite_code = invite.code if invite else "unknown"
        is_fake = self.service.is_fake_member(member)

        await self.service.record_member_join(
            guild_id=member.guild.id,
            member_id=member.id,
            inviter_id=inviter.id if inviter else None,
            invite_code=invite_code,
            is_fake=is_fake,
        )

        channel_id = await self.service.get_invite_channel_id(member.guild.id)
        if not channel_id:
            return

        channel = member.guild.get_channel(channel_id)
        if not isinstance(channel, discord.TextChannel):
            return

        inviter_text = inviter.mention if inviter else "Unknown"
        message = (
            f"{member.mention} joined the server.\n"
            f"Invited by: {inviter_text}\n"
            f"Invite code: {invite_code}"
        )

        try:
            await channel.send(message)
        except discord.Forbidden:
            logger.warning("Missing permission to send invite log in channel %s", channel_id)
        except discord.HTTPException as exc:
            logger.warning("Failed to send invite log in guild %s: %s", member.guild.id, exc)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        await self.service.record_member_remove(member.guild.id, member.id)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        if invite.guild:
            await self.service.cache_guild_invites(invite.guild)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite):
        if invite.guild:
            await self.service.cache_guild_invites(invite.guild)


async def setup(bot):
    await bot.add_cog(InviteTracker(bot))
