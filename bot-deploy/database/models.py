"""SQLAlchemy models for invite tracking."""

from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base


Base = declarative_base()


class InviteGuildSettings(Base):
    """Per-guild invite tracking settings."""

    __tablename__ = "invite_guild_settings"

    guild_id = Column(BigInteger, primary_key=True)
    invite_log_channel_id = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class InviteStatistics(Base):
    """Aggregated invite counters per inviter per guild."""

    __tablename__ = "invite_statistics"
    __table_args__ = (
        UniqueConstraint("guild_id", "inviter_id", name="uq_invite_statistics_guild_inviter"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    inviter_id = Column(BigInteger, nullable=False, index=True)
    total_invites = Column(Integer, default=0, nullable=False)
    joined_members = Column(Integer, default=0, nullable=False)
    left_members = Column(Integer, default=0, nullable=False)
    fake_invites = Column(Integer, default=0, nullable=False)
    net_invites = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class InviteLog(Base):
    """One row per detected member join through an invite."""

    __tablename__ = "invite_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    member_id = Column(BigInteger, nullable=False, index=True)
    inviter_id = Column(BigInteger, nullable=True, index=True)
    invite_code = Column(String(128), nullable=True)
    is_fake = Column(Boolean, default=False, nullable=False)
    joined_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    left_at = Column(DateTime, nullable=True)
