"""Discord invite tracking event listeners."""

from __future__ import annotations

import asyncio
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
        self.join_queues: dict[int, asyncio.Queue[discord.Member | None]] = {}
        self.join_workers: dict[int, asyncio.Task] = {}

    async def cog_load(self):
        await self.service.create_tables()

    def cog_unload(self):
        for guild_id, task in self.join_workers.items():
            if not task.done():
                logger.info("Cancelling invite join queue worker for guild %s", guild_id)
                task.cancel()

    @commands.Cog.listener()
    async def on_ready(self):
        logger.info("Caching invites for %s guild(s)", len(self.bot.guilds))
        for guild in self.bot.guilds:
            await self.service.cache_guild_invites(guild)
            self._ensure_join_worker(guild.id)
        logger.info("Invite cache is ready")

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        queue = self._ensure_join_worker(member.guild.id)
        await queue.put(member)

    async def _process_member_join(self, member: discord.Member):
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

    def _ensure_join_worker(self, guild_id: int) -> asyncio.Queue[discord.Member | None]:
        queue = self.join_queues.get(guild_id)
        if queue is None:
            queue = asyncio.Queue()
            self.join_queues[guild_id] = queue

        task = self.join_workers.get(guild_id)
        if task is None or task.done():
            self.join_workers[guild_id] = self.bot.loop.create_task(
                self._join_worker(guild_id, queue),
                name=f"invite-join-worker-{guild_id}",
            )

        return queue

    async def _join_worker(self, guild_id: int, queue: asyncio.Queue[discord.Member | None]):
        while True:
            member = await queue.get()
            try:
                if member is None:
                    return
                await self._process_member_join(member)
            except Exception:
                logger.exception("Failed to process queued member join in guild %s", guild_id)
            finally:
                queue.task_done()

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
