"""
Database models and setup for the Discord bot.
Uses SQLAlchemy for ORM with support for both SQLite and PostgreSQL.
"""

from datetime import datetime
from sqlalchemy import create_engine, Column, BigInteger, String, Boolean, DateTime, Text, Integer, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from bot.config import Config

# Create base class for models
Base = declarative_base()


class GuildSettings(Base):
    """Server-specific settings."""
    __tablename__ = "guild_settings"
    
    guild_id = Column(BigInteger, primary_key=True)
    prefix = Column(String(10), default=Config.BOT_PREFIX)
    log_channel_id = Column(BigInteger, nullable=True)
    welcome_channel_id = Column(BigInteger, nullable=True)
    welcome_message = Column(Text, nullable=True)
    welcome_image_url = Column(String, nullable=True)
    welcome_thumbnail_url = Column(String, nullable=True)
    welcome_enabled = Column(Boolean, default=False)
    welcome_embed_color = Column(String(10), default="#fef08a") # Added welcome color
    auto_role_id = Column(BigInteger, nullable=True)
    auto_bot_role_id = Column(BigInteger, nullable=True)
    anti_spam_enabled = Column(Boolean, default=False)
    anti_link_enabled = Column(Boolean, default=False)
    embed_color = Column(String(10), default=hex(Config.EMBED_COLOR))
    
    # AI Chatbot Settings
    ai_enabled = Column(Boolean, default=False)
    ai_channel_id = Column(BigInteger, nullable=True)
    ai_model = Column(String(100), default="nvidia/nemotron-3-nano-30b-a3b:free")
    ai_system_prompt = Column(Text, default="You are a helpful and friendly AI assistant inside a Discord server.")
    ai_memory_enabled = Column(Boolean, default=True)
    ai_memory_limit = Column(Integer, default=10)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Warning(Base):
    """User warnings."""
    __tablename__ = "warnings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    user_id = Column(BigInteger, nullable=False)
    moderator_id = Column(BigInteger, nullable=False)
    reason = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ModerationLog(Base):
    """Moderation action logs."""
    __tablename__ = "moderation_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    user_id = Column(BigInteger, nullable=False)
    moderator_id = Column(BigInteger, nullable=False)
    action_type = Column(String(50), nullable=False)  # ban, kick, mute, warn, etc.
    reason = Column(Text, nullable=True)
    duration = Column(String(50), nullable=True)  # For mutes
    created_at = Column(DateTime, default=datetime.utcnow)


class CommandSettings(Base):
    """Per-server command enable/disable settings."""
    __tablename__ = "command_settings"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    command_name = Column(String(100), nullable=False)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Webhook(Base):
    """Stored webhooks for guilds."""
    __tablename__ = "webhooks"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    name = Column(String(100), nullable=False)
    webhook_url = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)




class Announcement(Base):
    """Announcement history."""
    __tablename__ = "announcements"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    title = Column(String(256), nullable=False)
    description = Column(Text, nullable=False)
    color = Column(String(10), nullable=True)
    image_url = Column(Text, nullable=True)
    thumbnail_url = Column(Text, nullable=True)
    footer_text = Column(String(200), nullable=True)
    sent_by = Column(BigInteger, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ReactionRole(Base):
    """Reaction role mappings."""
    __tablename__ = "reaction_roles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    message_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    emoji = Column(String(100), nullable=False)  # Can be unicode or custom emoji ID
    role_id = Column(BigInteger, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class ButtonRole(Base):
    """Button role configuration."""
    __tablename__ = "button_roles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    channel_id = Column(BigInteger, nullable=False)
    message_id = Column(BigInteger, nullable=False)
    role_id = Column(BigInteger, nullable=False)
    label = Column(String(80), nullable=True)
    emoji = Column(String(100), nullable=True)
    style = Column(String(20), default="primary")
    created_at = Column(DateTime, default=datetime.utcnow)


class CustomCommand(Base):
    """User-defined custom commands."""
    __tablename__ = "custom_commands"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False)
    name = Column(String(50), nullable=False)  # The trigger (e.g. "wifi")
    response = Column(Text, nullable=False)    # The output (e.g. "Password is 123")
    image_url = Column(String, nullable=True)  # Optional image
    send_as_embed = Column(Boolean, default=False) # Send as embed?
    created_at = Column(DateTime, default=datetime.utcnow)


class DashboardUser(Base):
    """User who has logged into the dashboard."""
    __tablename__ = "dashboard_users"
    
    id = Column(BigInteger, primary_key=True)  # Discord User ID
    username = Column(String(100))
    avatar = Column(String(100), nullable=True)
    is_admin = Column(Boolean, default=False)
    visit_count = Column(Integer, default=0)
    last_visit = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserMemory(Base):
    """Stores chat history for AI memory, per user per guild."""
    __tablename__ = "user_memory"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    guild_id = Column(BigInteger, nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    messages = Column(JSON, default=list)  # List of message dicts
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DashboardActionLog(Base):
    """Audit logs for actions performed in the dashboard."""
    __tablename__ = "dashboard_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    username = Column(String(100), nullable=False)
    action = Column(String(200), nullable=False)
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), nullable=True) # Optional context
    created_at = Column(DateTime, default=datetime.utcnow)


class Database:
    """Database manager class."""
    
    def __init__(self, database_url: str = None):
        """Initialize database connection."""
        self.database_url = database_url or Config.DATABASE_URL
        if self.database_url.startswith("postgres://"):
            self.database_url = self.database_url.replace("postgres://", "postgresql+psycopg2://", 1)
        elif self.database_url.startswith("postgresql://"):
            self.database_url = self.database_url.replace("postgresql://", "postgresql+psycopg2://", 1)
        
        # Create engine
        if self.database_url.startswith("sqlite"):
            self.engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False}
            )
        else:
            self.engine = create_engine(self.database_url)
        
        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
            expire_on_commit=False
        )
    
    def create_tables(self):
        """Create all database tables."""
        Base.metadata.create_all(bind=self.engine)
        self._check_and_migrate()
    
    def _check_and_migrate(self):
        """Check for missing columns and add them if necessary."""
        # Minimal migration for welcome_embed_color
        from sqlalchemy import text
        
        session = self.get_session()
        try:
            # Check if welcome_embed_color exists
            try:
                session.execute(text("SELECT welcome_embed_color FROM guild_settings LIMIT 1"))
            except Exception:
                session.rollback()
                print("Adding missing column: welcome_embed_color")
                try:
                    stmt = "ALTER TABLE guild_settings ADD COLUMN welcome_embed_color VARCHAR(10) DEFAULT '#fef08a'"
                    session.execute(text(stmt))
                    session.commit()
                    print("Migration successful.")
                except Exception as e:
                    print(f"Migration failed (might exist): {e}")
                    session.rollback()

            # Check if ai_enabled exists
            try:
                session.execute(text("SELECT ai_enabled FROM guild_settings LIMIT 1"))
            except Exception:
                session.rollback()
                print("Adding missing columns: AI Chatbot settings")
                try:
                    # SQLite fallback check
                    if self.database_url.startswith("sqlite"):
                        stmts = [
                            "ALTER TABLE guild_settings ADD COLUMN ai_enabled BOOLEAN DEFAULT FALSE",
                            "ALTER TABLE guild_settings ADD COLUMN ai_channel_id BIGINT",
                            "ALTER TABLE guild_settings ADD COLUMN ai_model VARCHAR(100) DEFAULT 'nvidia/nemotron-3-nano-30b-a3b:free'",
                            "ALTER TABLE guild_settings ADD COLUMN ai_system_prompt TEXT DEFAULT 'You are a helpful and friendly AI assistant inside a Discord server.'",
                            "ALTER TABLE guild_settings ADD COLUMN ai_memory_enabled BOOLEAN DEFAULT TRUE",
                            "ALTER TABLE guild_settings ADD COLUMN ai_memory_limit INTEGER DEFAULT 10"
                        ]
                        for s in stmts:
                            session.execute(text(s))
                    else:
                        # Postgres can do it in one
                        stmt = """
                        ALTER TABLE guild_settings 
                        ADD COLUMN ai_enabled BOOLEAN DEFAULT FALSE,
                        ADD COLUMN ai_channel_id BIGINT,
                        ADD COLUMN ai_model VARCHAR(100) DEFAULT 'mistralai/mistral-7b-instruct',
                        ADD COLUMN ai_system_prompt TEXT DEFAULT 'You are a helpful and friendly AI assistant inside a Discord server.',
                        ADD COLUMN ai_memory_enabled BOOLEAN DEFAULT TRUE,
                        ADD COLUMN ai_memory_limit INTEGER DEFAULT 10
                        """
                        session.execute(text(stmt))
                    session.commit()
                    print("AI Migration successful.")
                except Exception as e:
                    print(f"AI Migration failed: {e}")
                    session.rollback()

            # Check if is_admin exists in dashboard_users
            try:
                session.execute(text("SELECT is_admin FROM dashboard_users LIMIT 1"))
            except Exception:
                session.rollback()
                print("Adding missing column: is_admin to dashboard_users")
                try:
                    stmt = "ALTER TABLE dashboard_users ADD COLUMN is_admin BOOLEAN DEFAULT FALSE"
                    session.execute(text(stmt))
                    session.commit()
                    print("Admin Migration successful.")
                except Exception as e:
                    print(f"Admin Migration failed: {e}")
                    session.rollback()
        finally:
            session.close()
    
    def get_session(self):
        """Get a new database session."""
        session = self.SessionLocal()
        # Monkey patch commit to log
        original_commit = session.commit
        def commit_with_log():
            try:
                original_commit()
                print("✅ Database commit successful (Data saved!)")
            except Exception as e:
                print(f"❌ Database commit failed: {e}")
                raise e
        session.commit = commit_with_log
        return session
    
    def get_guild_settings(self, guild_id: int):
        """Get or create guild settings."""
        session = self.get_session()
        try:
            settings = session.query(GuildSettings).filter_by(guild_id=guild_id).first()
            if not settings:
                settings = GuildSettings(guild_id=guild_id)
                session.add(settings)
                session.commit()
                session.refresh(settings)
            return settings
        finally:
            session.close()
    
    def update_guild_settings(self, guild_id: int, **kwargs):
        """Update guild settings."""
        session = self.get_session()
        try:
            settings = session.query(GuildSettings).filter_by(guild_id=guild_id).first()
            if not settings:
                settings = GuildSettings(guild_id=guild_id)
                session.add(settings)
            
            for key, value in kwargs.items():
                if hasattr(settings, key):
                    setattr(settings, key, value)
            
            settings.updated_at = datetime.utcnow()
            session.commit()
            session.refresh(settings)
            return settings
        finally:
            session.close()
    
    def add_warning(self, guild_id: int, user_id: int, moderator_id: int, reason: str):
        """Add a warning to a user."""
        session = self.get_session()
        try:
            warning = Warning(
                guild_id=guild_id,
                user_id=user_id,
                moderator_id=moderator_id,
                reason=reason
            )
            session.add(warning)
            session.commit()
            return warning
        finally:
            session.close()
    
    def get_warnings(self, guild_id: int, user_id: int):
        """Get all warnings for a user in a guild."""
        session = self.get_session()
        try:
            warnings = session.query(Warning).filter_by(
                guild_id=guild_id,
                user_id=user_id
            ).order_by(Warning.created_at.desc()).all()
            return warnings
        finally:
            session.close()
    
    def log_moderation_action(self, guild_id: int, user_id: int, moderator_id: int,
                             action_type: str, reason: str = None, duration: str = None):
        """Log a moderation action."""
        session = self.get_session()
        try:
            log = ModerationLog(
                guild_id=guild_id,
                user_id=user_id,
                moderator_id=moderator_id,
                action_type=action_type,
                reason=reason,
                duration=duration
            )
            session.add(log)
            session.commit()
            return log
        finally:
            session.close()
    
    def get_known_guild_ids(self):
        """Get list of IDs for all guilds the bot is in (has settings for)."""
        session = self.get_session()
        try:
            results = session.query(GuildSettings.guild_id).all()
            return {r[0] for r in results}
        finally:
            session.close()

    def get_all_command_settings(self, guild_id: int):
        """Get all command settings for a guild."""
        session = self.get_session()
        try:
            settings = session.query(CommandSettings).filter_by(guild_id=guild_id).all()
            return {s.command_name: s.enabled for s in settings}
        finally:
            session.close()

    def is_command_enabled(self, guild_id: int, command_name: str):
        """Check if a command is enabled for a guild."""
        session = self.get_session()
        try:
            setting = session.query(CommandSettings).filter_by(
                guild_id=guild_id,
                command_name=command_name
            ).first()
            
            # If no setting exists, command is enabled by default
            return setting.enabled if setting else True
        finally:
            session.close()
    
    def set_command_enabled(self, guild_id: int, command_name: str, enabled: bool):
        """Enable or disable a command for a guild."""
        session = self.get_session()
        try:
            setting = session.query(CommandSettings).filter_by(
                guild_id=guild_id,
                command_name=command_name
            ).first()
            
            if not setting:
                setting = CommandSettings(
                    guild_id=guild_id,
                    command_name=command_name,
                    enabled=enabled
                )
                session.add(setting)
            else:
                setting.enabled = enabled
            
            session.commit()
            return setting
        finally:
            session.close()

    def update_dashboard_user(self, user_id: int, username: str, avatar: str):
        """Update or create a dashboard user record."""
        session = self.get_session()
        try:
            user = session.query(DashboardUser).filter_by(id=user_id).first()
            if not user:
                user = DashboardUser(
                    id=user_id,
                    username=username,
                    avatar=avatar,
                    visit_count=1
                )
                session.add(user)
            else:
                user.username = username
                user.avatar = avatar
                user.visit_count += 1
                user.last_visit = datetime.utcnow()
            
            session.commit()
            return user
        except Exception as e:
            print(f"Failed to update dashboard user: {e}")
            session.rollback()
        finally:
            session.close()
    
    def get_dashboard_users(self):
        """Get all dashboard users sorted by visits."""
        session = self.get_session()
        try:
            return session.query(DashboardUser).order_by(DashboardUser.visit_count.desc()).all()
        finally:
            session.close()

    def get_dashboard_user(self, user_id: int):
        """Get a specific dashboard user."""
        session = self.get_session()
        try:
            return session.query(DashboardUser).filter_by(id=user_id).first()
        finally:
            session.close()

    def set_user_admin(self, user_id: int, is_admin: bool):
        """Update a user's admin status."""
        session = self.get_session()
        try:
            user = session.query(DashboardUser).filter_by(id=user_id).first()
            if user:
                user.is_admin = is_admin
                session.commit()
                return True
            return False
        except Exception as e:
            print(f"Failed to set user admin: {e}")
            session.rollback()
            return False
        finally:
            session.close()

    def get_user_memory(self, guild_id: int, user_id: int):
        """Get the memory messages for a specific user in a guild."""
        session = self.get_session()
        try:
            mem = session.query(UserMemory).filter_by(guild_id=guild_id, user_id=user_id).first()
            return mem.messages if mem else []
        finally:
            session.close()

    def update_user_memory(self, guild_id: int, user_id: int, messages: list):
        """Update or create user memory."""
        session = self.get_session()
        try:
            mem = session.query(UserMemory).filter_by(guild_id=guild_id, user_id=user_id).first()
            if not mem:
                mem = UserMemory(guild_id=guild_id, user_id=user_id, messages=messages)
                session.add(mem)
            else:
                mem.messages = messages
            session.commit()
        finally:
            session.close()

    def clear_user_memory(self, guild_id: int, user_id: int):
        """Clear memory for a specific user in a guild."""
        session = self.get_session()
        try:
            session.query(UserMemory).filter_by(guild_id=guild_id, user_id=user_id).delete()
            session.commit()
        finally:
            session.close()

    def log_dashboard_action(self, user_id: int, username: str, action: str, details: str = None, ip_address: str = None):
        """Log an action performed in the dashboard."""
        session = self.get_session()
        try:
            log_entry = DashboardActionLog(
                user_id=user_id,
                username=username,
                action=action,
                details=details,
                ip_address=ip_address
            )
            session.add(log_entry)
            session.commit()
        except Exception as e:
            print(f"Failed to save dashboard log: {e}")
            session.rollback()
        finally:
            session.close()

    def get_dashboard_logs(self, limit: int = 100):
        """Fetch the most recent dashboard action logs."""
        session = self.get_session()
        try:
            return session.query(DashboardActionLog).order_by(DashboardActionLog.created_at.desc()).limit(limit).all()
        finally:
            session.close()

# Create global database instance
db = Database()
