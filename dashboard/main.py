"""
Main dashboard application using FastAPI.
"""

from fastapi import FastAPI, Request, HTTPException, Form, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
import sys
from pathlib import Path
import logging
import httpx

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from bot.config import Config
from bot.database import db
from dashboard.auth import oauth

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
# Create FastAPI app with default docs disabled (we use custom pages)
app = FastAPI(
    title="Som DVPS Dashboard", 
    version="1.0.0",
    docs_url=None,
    redoc_url=None
)

# Setup templates
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

# Setup static files
static_path = Path(__file__).parent / "static"
static_path.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


def get_current_user(session_token: str = Cookie(None)):
    """Get current user from session token."""
    if not session_token:
        return None
    
    try:
        user_data = oauth.verify_session_token(session_token)
        return user_data
    except:
        return None


def require_auth(session_token: str = Cookie(None)):
    """Require authentication."""
    user = get_current_user(session_token)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


async def fetch_guild_info(guild_id: int):
    """Fetch guild info using Bot Token."""
    url = f"https://discord.com/api/v10/guilds/{guild_id}"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            logger.error(f"Failed to fetch guild info: {e}")
            
    return None


async def fetch_guild_channels(guild_id: str):
    """Fetch text channels for a guild using Bot Token."""
    url = f"https://discord.com/api/v10/guilds/{guild_id}/channels"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers)
            if response.status_code == 200:
                channels = response.json()
                # Filter for text channels (type 0) and news channels (type 5)
                return [c for c in channels if c["type"] in (0, 5)]
        except Exception as e:
            logger.error(f"Failed to fetch channels: {e}")
            
    return []


async def fetch_bot_guilds():
    """Fetch all guilds the bot is currently in."""
    url = "https://discord.com/api/v10/users/@me/guilds"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers)
            if response.status_code == 200:
                guilds = response.json()
                return {int(g["id"]) for g in guilds}
        except Exception as e:
            logger.error(f"Failed to fetch bot guilds: {e}")
            
    return set()


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, session_token: str = Cookie(None)):
    """Home page."""
    user = get_current_user(session_token)
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "user": user,
            "config": Config
        }
    )


@app.get("/login")
async def login():
    """Redirect to Discord OAuth."""
    return RedirectResponse(oauth.get_oauth_url())


@app.get("/callback")
async def callback(code: str = None):
    """OAuth callback."""
    if not code:
        return RedirectResponse("/")
    
    try:
        # Exchange code for token
        token_data = await oauth.exchange_code(code)
        access_token = token_data["access_token"]
        
        # Get user info
        user_info = await oauth.get_user_info(access_token)
        
        # Cache admin guilds to prevent rate limits
        try:
            guilds = await oauth.get_user_guilds(access_token)
            admin_guilds = [
                int(g["id"]) for g in guilds 
                if (int(g.get("permissions", 0)) & 0x8) or g.get("owner", False)
            ]
        except:
            admin_guilds = []

        # Store access token in user data
        user_data = {
            "id": user_info["id"],
            "username": user_info["username"],
            "discriminator": user_info.get("discriminator", "0"),
            "avatar": user_info.get("avatar"),
            "access_token": access_token,
            "admin_guilds": admin_guilds
        }
        
        # Create session token
        session_token = oauth.create_session_token(user_data)
        
        # Redirect to dashboard
        response = RedirectResponse("/dashboard")
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            max_age=86400  # 24 hours
        )
        
        return response
        
    except Exception as e:
        logger.error(f"OAuth callback error: {e}")
        return RedirectResponse("/")


@app.get("/logout")
async def logout():
    """Logout user."""
    response = RedirectResponse("/")
    response.delete_cookie("session_token")
    return response


# Documentation Routes
@app.get("/docs/introduction", response_class=HTMLResponse)
async def docs_introduction(request: Request):
    """Documentation - Introduction page."""
    return templates.TemplateResponse(
        "docs_introduction.html",
        {
            "request": request,
            "config": Config,
            "active_page": "introduction"
        }
    )


@app.get("/docs/setup", response_class=HTMLResponse)
async def docs_setup(request: Request):
    """Documentation - Setup page."""
    return templates.TemplateResponse(
        "docs_setup.html",
        {
            "request": request,
            "config": Config,
            "active_page": "setup"
        }
    )


@app.get("/docs/moderation", response_class=HTMLResponse)
async def docs_moderation(request: Request):
    """Documentation - Moderation page."""
    return templates.TemplateResponse(
        "docs_moderation.html",
        {
            "request": request,
            "config": Config,
            "active_page": "moderation"
        }
    )


@app.get("/docs/welcome", response_class=HTMLResponse)
async def docs_welcome(request: Request):
    """Documentation - Welcome Messages page."""
    return templates.TemplateResponse(
        "docs_welcome.html",
        {
            "request": request,
            "config": Config,
            "active_page": "welcome"
        }
    )


@app.get("/docs", response_class=HTMLResponse)
async def docs_redirect():
    """Redirect /docs to /docs/introduction."""
    return RedirectResponse("/docs/introduction")


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, session_token: str = Cookie(None)):
    """Dashboard page - shows user's servers."""
    try:
        user = require_auth(session_token)
    
        # Get user's guilds
        guilds = await oauth.get_user_guilds(user["access_token"])
        
        # Filter guilds where user has admin permissions
        # Permission value 0x8 = Administrator
        admin_guilds = [
            guild for guild in guilds
            if (int(guild.get("permissions", 0)) & 0x8) or guild.get("owner", False)
        ]
        
        # Get IDs of guilds the bot is actually in (from Discord API)
        bot_guilds = await fetch_bot_guilds()
        
        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "user": user,
                "guilds": admin_guilds,
                "bot_guilds": bot_guilds,
                "config": Config
            }
        )
        
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout")
        raise e
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load dashboard")


@app.get("/server/{guild_id}", response_class=HTMLResponse)
async def server_settings(
    request: Request,
    guild_id: int,
    session_token: str = Cookie(None)
):
    """Server settings page."""
    try:
        user = require_auth(session_token)
        
        # Verify access using cache if available
        if "admin_guilds" in user:
            if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            # Fallback for old sessions
            guilds = await oauth.get_user_guilds(user["access_token"])
            guild = next((g for g in guilds if int(g["id"]) == guild_id), None)
            
            if not guild:
                raise HTTPException(status_code=403, detail="Access denied")
            
            has_admin = (int(guild.get("permissions", 0)) & 0x8) or guild.get("owner", False)
            if not has_admin:
                raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        # Fetch guild info for display (using Bot Token)
        guild = await fetch_guild_info(guild_id)
        if not guild:
             raise HTTPException(status_code=404, detail="Guild not found or bot not in guild")
        
        # Get guild settings from database
        settings = db.get_guild_settings(guild_id)
        command_settings = db.get_all_command_settings(guild_id)
        
        # Fetch channels
        channels = await fetch_guild_channels(guild_id)
        
        return templates.TemplateResponse(
            "server.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "settings": settings,
                "command_settings": command_settings,
                "channels": channels,
                "config": Config
            }
        )
        
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout")
        raise
    except Exception as e:
        logger.error(f"Server settings error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load server settings")


@app.post("/server/{guild_id}/update")
async def update_server_settings(
    guild_id: int,
    session_token: str = Cookie(None),
    welcome_enabled: bool = Form(False),
    welcome_channel_id: int = Form(None),
    welcome_message: str = Form(None),
    welcome_image_url: str = Form(None),
    welcome_thumbnail_url: str = Form(None),
    anti_spam_enabled: bool = Form(False),
    anti_link_enabled: bool = Form(False)
):
    """Update server settings."""
    user = require_auth(session_token)
    
    try:
        # Verify access using cache
        if "admin_guilds" in user:
            if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            # Fallback for old sessions
            guilds = await oauth.get_user_guilds(user["access_token"])
            guild = next((g for g in guilds if int(g["id"]) == guild_id), None)
            
            if not guild:
                raise HTTPException(status_code=403, detail="Access denied")
            
            has_admin = (int(guild.get("permissions", 0)) & 0x8) or guild.get("owner", False)
            if not has_admin:
                raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        # Update settings
        db.update_guild_settings(
            guild_id=guild_id,
            welcome_enabled=welcome_enabled,
            welcome_channel_id=welcome_channel_id,
            welcome_message=welcome_message if welcome_message else None,
            welcome_image_url=welcome_image_url if welcome_image_url else None,
            welcome_thumbnail_url=welcome_thumbnail_url if welcome_thumbnail_url else None,
            anti_spam_enabled=anti_spam_enabled,
            anti_link_enabled=anti_link_enabled
        )
        
        logger.info(f"Settings updated for guild {guild_id} by user {user['id']}")
        
        return RedirectResponse(f"/server/{guild_id}", status_code=303)
        
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout", status_code=303)
        raise e
    except Exception as e:
        logger.error(f"Update settings error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update settings")


@app.post("/server/{guild_id}/toggle-command")
async def toggle_command(
    guild_id: int,
    session_token: str = Cookie(None),
    command_name: str = Form(...),
    enabled: bool = Form(...)
):
    """Toggle a command."""
    user = require_auth(session_token)
    
    try:
        # Verify access using cache
        if "admin_guilds" in user:
            if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            # Fallback for old sessions
            guilds = await oauth.get_user_guilds(user["access_token"])
            guild = next((g for g in guilds if int(g["id"]) == guild_id), None)
            
            if not guild:
                raise HTTPException(status_code=403, detail="Access denied")
            
            has_admin = (int(guild.get("permissions", 0)) & 0x8) or guild.get("owner", False)
            if not has_admin:
                raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        # Update setting
        db.set_command_enabled(guild_id, command_name, enabled)
        
        logger.info(f"Command {command_name} toggled to {enabled} in guild {guild_id}")
        
        return {"success": True}

    except HTTPException as e:
        if e.status_code == 401:
            # For AJAX requests, we might return 401, but redirect is safer for user flow
            # Or return JSON indicating needed login
            raise e 
        raise e
        
    except Exception as e:
        logger.error(f"Toggle command error: {e}")
        raise HTTPException(status_code=500, detail="Failed to toggle command")


def main():
    """Run the dashboard."""
    logger.info("Starting dashboard...")
    
    # Create database tables
    db.create_tables()
    
    # Run server
    # Print helpful access URL for Windows users
    print("\n" + "="*50)
    print("Dashboard is running! Access it at:")
    print("http://localhost:8000")
    print("="*50 + "\n")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level=Config.LOG_LEVEL.lower()
    )


if __name__ == "__main__":
    main()
