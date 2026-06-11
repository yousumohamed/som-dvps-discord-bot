"""Invite tracking business logic."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

import discord

from database.database import invite_db
from database.models import InviteGuildSettings, InviteLog, InviteStatistics


logger = logging.getLogger(__name__)


class InviteService:
    """Tracks invite usage and persists invite statistics."""

    fake_account_age = timedelta(days=7)

    def __init__(self):
        self.db = invite_db
        self.invite_cache: dict[int, dict[str, int]] = {}
        self.pending_invites: dict[int, list[discord.Invite]] = {}

    async def create_tables(self):
        await asyncio.to_thread(self.db.create_tables)

    async def cache_guild_invites(self, guild: discord.Guild):
        self.invite_cache[guild.id] = await self.fetch_invite_uses(guild)
        self.pending_invites.setdefault(guild.id, [])

    async def fetch_invite_uses(self, guild: discord.Guild) -> dict[str, int]:
        try:
            invites = await guild.invites()
            return {invite.code: invite.uses or 0 for invite in invites}
        except discord.Forbidden:
            logger.warning("Missing Manage Guild permission to read invites in guild %s", guild.id)
        except discord.HTTPException as exc:
            logger.warning("Failed to fetch invites for guild %s: %s", guild.id, exc)
        return {}

    async def detect_used_invite(self, guild: discord.Guild) -> discord.Invite | None:
        pending = self.pending_invites.setdefault(guild.id, [])
        if pending:
            return pending.pop(0)

        before = self.invite_cache.get(guild.id, {})
        try:
            invites = await guild.invites()
        except discord.Forbidden:
            logger.warning("Missing Manage Guild permission to detect used invite in guild %s", guild.id)
            return None
        except discord.HTTPException as exc:
            logger.warning("Failed to detect used invite in guild %s: %s", guild.id, exc)
            return None

        self.invite_cache[guild.id] = {invite.code: invite.uses or 0 for invite in invites}
        for invite in invites:
            previous_uses = before.get(invite.code, 0)
            current_uses = invite.uses or 0
            if current_uses > previous_uses:
                pending.extend(invite for _ in range(current_uses - previous_uses))

        if pending:
            return pending.pop(0)
        return None

    async def set_invite_channel(self, guild_id: int, channel_id: int):
        await asyncio.to_thread(self._set_invite_channel, guild_id, channel_id)

    def _set_invite_channel(self, guild_id: int, channel_id: int):
        session = self.db.get_session()
        try:
            settings = session.query(InviteGuildSettings).filter_by(guild_id=guild_id).first()
            if not settings:
                settings = InviteGuildSettings(guild_id=guild_id)
                session.add(settings)
            settings.invite_log_channel_id = channel_id
            settings.updated_at = datetime.utcnow()
            session.commit()
        finally:
            session.close()

    async def get_invite_channel_id(self, guild_id: int) -> int | None:
        return await asyncio.to_thread(self._get_invite_channel_id, guild_id)

    def _get_invite_channel_id(self, guild_id: int) -> int | None:
        session = self.db.get_session()
        try:
            settings = session.query(InviteGuildSettings).filter_by(guild_id=guild_id).first()
            return settings.invite_log_channel_id if settings else None
        finally:
            session.close()

    async def record_member_join(
        self,
        guild_id: int,
        member_id: int,
        inviter_id: int | None,
        invite_code: str | None,
        is_fake: bool,
    ):
        if inviter_id is None:
            return
        await asyncio.to_thread(
            self._record_member_join,
            guild_id,
            member_id,
            inviter_id,
            invite_code,
            is_fake,
        )

    def _record_member_join(
        self,
        guild_id: int,
        member_id: int,
        inviter_id: int,
        invite_code: str | None,
        is_fake: bool,
    ):
        session = self.db.get_session()
        try:
            stats = self._get_or_create_stats(session, guild_id, inviter_id)
            stats.total_invites += 1
            stats.joined_members += 1
            if is_fake:
                stats.fake_invites += 1
            self._refresh_net_invites(stats)

            session.add(
                InviteLog(
                    guild_id=guild_id,
                    member_id=member_id,
                    inviter_id=inviter_id,
                    invite_code=invite_code,
                    is_fake=is_fake,
                )
            )
            session.commit()
        finally:
            session.close()

    async def record_member_remove(self, guild_id: int, member_id: int):
        await asyncio.to_thread(self._record_member_remove, guild_id, member_id)

    def _record_member_remove(self, guild_id: int, member_id: int):
        session = self.db.get_session()
        try:
            invite_log = (
                session.query(InviteLog)
                .filter_by(guild_id=guild_id, member_id=member_id, left_at=None)
                .order_by(InviteLog.joined_at.desc())
                .first()
            )
            if not invite_log or invite_log.inviter_id is None:
                return

            invite_log.left_at = datetime.utcnow()
            stats = self._get_or_create_stats(session, guild_id, invite_log.inviter_id)
            stats.left_members += 1
            self._refresh_net_invites(stats)
            session.commit()
        finally:
            session.close()

    async def get_invite_summary(self, guild_id: int) -> list[InviteStatistics]:
        return await asyncio.to_thread(self._get_invite_summary, guild_id)

    def _get_invite_summary(self, guild_id: int) -> list[InviteStatistics]:
        session = self.db.get_session()
        try:
            return (
                session.query(InviteStatistics)
                .filter_by(guild_id=guild_id)
                .order_by(InviteStatistics.total_invites.desc(), InviteStatistics.net_invites.desc())
                .all()
            )
        finally:
            session.close()

    def is_fake_member(self, member: discord.Member) -> bool:
        created_at = member.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) - created_at < self.fake_account_age

    def _get_or_create_stats(self, session, guild_id: int, inviter_id: int) -> InviteStatistics:
        stats = session.query(InviteStatistics).filter_by(guild_id=guild_id, inviter_id=inviter_id).first()
        if stats:
            return stats

        stats = InviteStatistics(guild_id=guild_id, inviter_id=inviter_id)
        session.add(stats)
        session.flush()
        return stats

    def _refresh_net_invites(self, stats: InviteStatistics):
        stats.net_invites = stats.joined_members - stats.left_members - stats.fake_invites
        stats.updated_at = datetime.utcnow()


invite_service = InviteService()
