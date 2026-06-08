"""
Configuration management for the Discord bot.
Loads environment variables and provides configuration settings.
"""

import logging
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)


class Config:
    """Bot configuration class."""
    
    # Discord Bot Settings
    # Strip whitespace — extra spaces/newlines in env vars cause Discord API HTTP 500
    DISCORD_TOKEN = (os.getenv("DISCORD_TOKEN") or "").strip() or None
    DISCORD_CLIENT_ID = (
        os.getenv("DISCORD_CLIENT_ID") or os.getenv("CLIENT_ID") or ""
    ).strip() or None
    DISCORD_CLIENT_SECRET = (
        os.getenv("DISCORD_CLIENT_SECRET") or os.getenv("CLIENT_SECRET") or ""
    ).strip() or None
    
    # OpenRouter API — read dynamically so Discloud env vars are always picked up
    @classmethod
    def get_openrouter_key(cls) -> str:
        return os.getenv("OPENROUTER_API_KEY", "")
    
    # Keep the attribute for backwards compatibility  
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    
    # Database Settings
    _default_db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bot.db")).replace("\\", "/")
    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_default_db_path}")
    
    # Dashboard Settings
    DASHBOARD_SECRET_KEY = os.getenv("DASHBOARD_SECRET_KEY", "change-this-secret-key")
    DASHBOARD_URL = os.getenv("DASHBOARD_URL", "https://bot.somdvps.org/")
    REDIRECT_URI = os.getenv("REDIRECT_URI", "https://bot.somdvps.org/callback")
    
    # Bot Settings
    BOT_PREFIX = os.getenv("BOT_PREFIX", "!")
    EMBED_COLOR = int(os.getenv("EMBED_COLOR", "0x5865F2"), 16)
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    GUILD_ID = os.getenv("GUILD_ID")  # For instant command sync in dev
    OWNER_ID = os.getenv("OWNER_ID")  # Restrict dashboard to this user ID
    
    # List of user IDs that have admin access to the dashboard
    ADMIN_IDS = set()
    if OWNER_ID:
        ADMIN_IDS.add(str(OWNER_ID))
    
    # OAuth2 Settings
    OAUTH2_CLIENT_ID = DISCORD_CLIENT_ID
    OAUTH2_CLIENT_SECRET = DISCORD_CLIENT_SECRET
    OAUTH2_REDIRECT_URI = REDIRECT_URI
    
    # Discord OAuth2 URLs
    DISCORD_API_BASE = "https://discord.com/api/v10"
    DISCORD_OAUTH2_AUTHORIZE = f"{DISCORD_API_BASE}/oauth2/authorize"
    DISCORD_OAUTH2_TOKEN = f"{DISCORD_API_BASE}/oauth2/token"
    DISCORD_OAUTH2_REVOKE = f"{DISCORD_API_BASE}/oauth2/token/revoke"
    
    @classmethod
    def validate(cls):
        """Validate required configuration."""
        required = [
            ("DISCORD_TOKEN", cls.DISCORD_TOKEN),
            ("DISCORD_CLIENT_ID", cls.DISCORD_CLIENT_ID),
            ("DISCORD_CLIENT_SECRET", cls.DISCORD_CLIENT_SECRET),
        ]
        
        missing = [name for name, value in required if not value]
        
        if missing:
            raise ValueError(
                f"Missing required environment variables: {', '.join(missing)}\n"
                "Please check your .env file."
            )
        
        return True


# Soft validation on import — do NOT raise here so Vercel/dashboard can start
# even when bot-only env vars (DISCORD_TOKEN) are not set in Vercel.
import os as _os
_missing = []
if not _os.getenv("DISCORD_TOKEN"):
    _missing.append("DISCORD_TOKEN")
if not (_os.getenv("DISCORD_CLIENT_ID") or _os.getenv("CLIENT_ID")):
    _missing.append("CLIENT_ID")
if not (_os.getenv("DISCORD_CLIENT_SECRET") or _os.getenv("CLIENT_SECRET")):
    _missing.append("CLIENT_SECRET")
if _missing:
    logger.warning("Missing environment variables: %s", ", ".join(_missing))
