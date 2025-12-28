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
from bot.database import db, GuildSettings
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


async def fetch_guild_roles(guild_id: str):
    """Fetch roles for a guild."""
    url = f"https://discord.com/api/v10/guilds/{guild_id}/roles"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers)
            if response.status_code == 200:
                roles = response.json()
                return sorted(roles, key=lambda r: r.get("position", 0), reverse=True)
        except Exception as e:
            logger.error(f"Failed to fetch roles: {e}")
            
    return []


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
async def login(popup: bool = False, redirect: str = None):
    """Redirect to Discord OAuth."""
    state = "popup" if popup else ""
    if redirect:
        state += f"|{redirect}"
    return RedirectResponse(oauth.get_oauth_url(state=state))


@app.get("/callback")
async def callback(code: str = None, state: str = None, guild_id: str = None):
    """OAuth callback."""
    if not code:
        return RedirectResponse("/")
    
    try:
        # Exchange code for token
        token_data = await oauth.exchange_code(code)
        access_token = token_data["access_token"]
        
        # Get user info
        user_info = await oauth.get_user_info(access_token)
        
        # Store access token in user data
        # We DO NOT store admin_guilds here to avoid exceeding 4KB cookie limit
        user_data = {
            "id": user_info["id"],
            "username": user_info["username"],
            "discriminator": user_info.get("discriminator", "0"),
            "avatar": user_info.get("avatar"),
            "access_token": access_token
        }
        
        # Create session token
        session_token = oauth.create_session_token(user_data)
        
        # Redirect logic
        redirect_url = "/dashboard"
        is_popup = False
        
        # Handle state (popup or custom redirect)
        if state:
            if "popup" in state:
                is_popup = True
            if "|" in state:
                _, custom_url = state.split("|", 1)
                # Basic validation to prevent open redirects
                if custom_url.startswith("/"):
                    redirect_url = custom_url

        # Check for guild_id (Redirect after Bot Invite)
        if guild_id:
            redirect_url = f"/server/{guild_id}"

        # If it's a popup, return a script to close it and refresh opener
        if is_popup:
            content = """
            <html>
                <script>
                    if (window.opener) {
                        window.opener.location.href = '""" + redirect_url + """';
                        window.close();
                    } else {
                        window.location.href = '""" + redirect_url + """';
                    }
                </script>
            </html>
            """
            response = HTMLResponse(content=content)
        else:
            response = RedirectResponse(redirect_url)
            
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=True, 
            samesite='Lax',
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


@app.get("/invite-bot")
async def invite_bot(guild_id: str = None):
    """Redirect to Bot Invite URL."""
    return RedirectResponse(oauth.get_bot_invite_url(guild_id=guild_id))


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


@app.get("/docs/giveaways", response_class=HTMLResponse)
async def docs_giveaways(request: Request):
    """Documentation - Giveaways page."""
    return templates.TemplateResponse(
        "docs_giveaways.html",
        {
            "request": request,
            "config": Config,
            "active_page": "giveaways"
        }
    )


@app.get("/docs/roles", response_class=HTMLResponse)
async def docs_roles(request: Request):
    """Documentation - Reaction Roles page."""
    return templates.TemplateResponse(
        "docs_roles.html",
        {
            "request": request,
            "config": Config,
            "active_page": "roles"
        }
    )


@app.get("/docs/webhooks", response_class=HTMLResponse)
async def docs_webhooks(request: Request):
    """Documentation - Webhooks page."""
    return templates.TemplateResponse(
        "docs_webhooks.html",
        {
            "request": request,
            "config": Config,
            "active_page": "webhooks"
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
    welcome_embed_color: str = Form(None),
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
            welcome_embed_color=welcome_embed_color if welcome_embed_color else "#fef08a",
            anti_spam_enabled=anti_spam_enabled,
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


@app.get("/server/{guild_id}/webhooks", response_class=HTMLResponse)
async def server_webhooks(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Webhook management page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id)
        
        # Verify access
        if "admin_guilds" in user:
            if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            guilds = await oauth.get_user_guilds(user["access_token"])
            if not any(int(g["id"]) == guild_id for g in guilds):
                 raise HTTPException(status_code=403, detail="Access denied")

        channels = await fetch_guild_channels(guild_id)
        
        # Fetch webhooks from DB
        from bot.database import Webhook as WebhookModel
        session = db.get_session()
        try:
            webhooks = session.query(WebhookModel).filter_by(guild_id=guild_id).all()
        finally:
            session.close()
        
        return templates.TemplateResponse(
            "webhooks.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "channels": channels,
                "webhooks": webhooks,
                "config": Config
            }
        )
    except Exception as e:
        logger.error(f"Webhooks page error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load page")


@app.get("/server/{guild_id}/giveaways", response_class=HTMLResponse)
async def server_giveaways(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Giveaway management page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id)
        
        if "admin_guilds" in user:
            if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            guilds = await oauth.get_user_guilds(user["access_token"])
            if not any(int(g["id"]) == guild_id for g in guilds):
                 raise HTTPException(status_code=403, detail="Access denied")
        
        channels = await fetch_guild_channels(guild_id)
        
        return templates.TemplateResponse(
            "giveaways.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "channels": channels,
                "config": Config
            }
        )
    except Exception as e:
        logger.error(f"Giveaways page error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load page")


@app.get("/server/{guild_id}/reaction-roles", response_class=HTMLResponse)
async def server_reaction_roles(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Reaction Roles management page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id)
        
        if "admin_guilds" in user:
             if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            guilds = await oauth.get_user_guilds(user["access_token"])
            if not any(int(g["id"]) == guild_id for g in guilds):
                 raise HTTPException(status_code=403, detail="Access denied")
        
        channels = await fetch_guild_channels(guild_id)
        roles = await fetch_guild_roles(guild_id)
        
        return templates.TemplateResponse(
            "reaction_roles.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "channels": channels,
                "roles": roles,
                "config": Config
            }
        )
    except Exception as e:
        logger.error(f"RR page error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load page")


@app.get("/server/{guild_id}/custom-commands", response_class=HTMLResponse)
async def server_custom_commands(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Custom Commands management page."""
    try:
        user = require_auth(session_token)
        
        # OWNER RESTRICTION
        if Config.OWNER_ID and str(user["id"]) != str(Config.OWNER_ID):
             raise HTTPException(status_code=403, detail="Custom Commands are restricted to the bot owner.")

        guild = await fetch_guild_info(guild_id)
        
        # Verify access
        if "admin_guilds" in user:
             if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            guilds = await oauth.get_user_guilds(user["access_token"])
            if not any(int(g["id"]) == guild_id for g in guilds):
                 raise HTTPException(status_code=403, detail="Access denied")

        # Fetch commands
        from bot.database import CustomCommand
        session = db.get_session()
        try:
            commands = session.query(CustomCommand).filter_by(guild_id=guild_id).order_by(CustomCommand.created_at.desc()).all()
        finally:
            session.close()
            
        return templates.TemplateResponse(
            "custom_commands.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "commands": commands,
                "config": Config
            }
        )
    except Exception as e:
        logger.error(f"Custom Commands page error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load page")


@app.post("/server/{guild_id}/custom-commands/create")
async def create_custom_command(
    guild_id: int,
    session_token: str = Cookie(None),
    name: str = Form(...),
    response: str = Form(...),
    image_url: str = Form(None),
    send_as_embed: bool = Form(False)
):
    """Create a custom command."""
    user = require_auth(session_token)
    
    # OWNER RESTRICTION
    if Config.OWNER_ID and str(user["id"]) != str(Config.OWNER_ID):
             raise HTTPException(status_code=403, detail="Custom Commands are restricted to the bot owner.")
    
    # Verify access logic (reused)
    if "admin_guilds" in user and guild_id not in user["admin_guilds"]:
         raise HTTPException(status_code=403, detail="Access denied")
         
    # Clean name
    name = name.strip().lower().replace(" ", "")
    response = response.strip()
    
    from bot.database import CustomCommand
    session = db.get_session()
    try:
        # Check limit (e.g. 50 commands)
        count = session.query(CustomCommand).filter_by(guild_id=guild_id).count()
        if count >= 50:
            raise HTTPException(status_code=400, detail="Command limit reached (50)")
        
        # Check overwrite
        existing = session.query(CustomCommand).filter_by(guild_id=guild_id, name=name).first()
        if existing:
            existing.response = response
            existing.image_url = image_url if image_url and image_url.strip() else None
            existing.send_as_embed = send_as_embed
        else:
            cmd = CustomCommand(
                guild_id=guild_id, 
                name=name, 
                response=response,
                image_url=image_url if image_url and image_url.strip() else None,
                send_as_embed=send_as_embed
            )
            session.add(cmd)
            
        session.commit()
    except Exception as e:
        logger.error(f"Create command error: {e}")
        raise HTTPException(status_code=500, detail="Failed to create command")
    finally:
        session.close()
        
    return RedirectResponse(f"/server/{guild_id}/custom-commands", status_code=303)


@app.post("/server/{guild_id}/custom-commands/delete")
async def delete_custom_command(
    guild_id: int,
    session_token: str = Cookie(None),
    command_id: int = Form(...)
):
    """Delete a custom command."""
    user = require_auth(session_token)
    
    # OWNER RESTRICTION
    if Config.OWNER_ID and str(user["id"]) != str(Config.OWNER_ID):
             raise HTTPException(status_code=403, detail="Custom Commands are restricted to the bot owner.")

    # Access Check
    if "admin_guilds" in user and guild_id not in user["admin_guilds"]:
         raise HTTPException(status_code=403, detail="Access denied")
         
    from bot.database import CustomCommand
    session = db.get_session()
    try:
        cmd = session.query(CustomCommand).filter_by(guild_id=guild_id, id=command_id).first()
        if cmd:
            session.delete(cmd)
            session.commit()
    finally:
        session.close()
        
    return RedirectResponse(f"/server/{guild_id}/custom-commands", status_code=303)


@app.get("/server/{guild_id}/autorole", response_class=HTMLResponse)
async def server_autorole(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Auto Role configuration page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id)
        
        if "admin_guilds" in user:
             if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            guilds = await oauth.get_user_guilds(user["access_token"])
            if not any(int(g["id"]) == guild_id for g in guilds):
                 raise HTTPException(status_code=403, detail="Access denied")
        
        roles = await fetch_guild_roles(guild_id)
        
        # Get settings
        session = db.get_session()
        try:
             settings = session.query(GuildSettings).filter_by(guild_id=guild_id).first()
             if not settings:
                 settings = GuildSettings(guild_id=guild_id)
                 session.add(settings)
                 session.commit()
        finally:
             session.close()

        return templates.TemplateResponse(
            "autorole.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "roles": roles,
                "settings": settings,
                "config": Config
            }
        )
    except Exception as e:
        logger.error(f"Auto Role page error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load page")


@app.post("/server/{guild_id}/autorole/update")
async def update_autorole(
    guild_id: int,
    session_token: str = Cookie(None),
    role_id: str = Form(None),
    bot_role_id: str = Form(None)
):
    """Update auto role settings."""
    user = require_auth(session_token)
    
    session = db.get_session()
    try:
        settings = session.query(GuildSettings).filter_by(guild_id=guild_id).first()
        if not settings:
            settings = GuildSettings(guild_id=guild_id)
            session.add(settings)
        
        # Update member role
        if role_id and role_id.strip():
            settings.auto_role_id = int(role_id)
        else:
            settings.auto_role_id = None
            
        # Update bot role
        if bot_role_id and bot_role_id.strip():
            settings.auto_bot_role_id = int(bot_role_id)
        else:
            settings.auto_bot_role_id = None
            
        session.commit()
    except Exception as e:
        logger.error(f"Failed to update auto role: {e}")
        raise HTTPException(status_code=500, detail="Failed to update settings")
    finally:
        session.close()
        
    return RedirectResponse(f"/server/{guild_id}", status_code=303)


@app.post("/server/{guild_id}/reaction-roles/create")
async def create_reaction_role(
    guild_id: int,
    request: Request,
    session_token: str = Cookie(None)
):
    """Create a reaction role message with buttons."""
    user = require_auth(session_token)
    
    # Parse Form Data manually since it has lists
    form = await request.form()
    
    channel_id = form.get("channel_id")
    title = form.get("title")
    description = form.get("description")
    image_url = form.get("image_url")
    color_hex = form.get("color", "#3b82f6")
    try:
        color = int(color_hex.lstrip('#'), 16)
    except:
        color = 0x3b82f6
    
    # Arrays
    labels = form.getlist("labels[]")
    emojis = form.getlist("emojis[]")
    roles = form.getlist("roles[]")
    styles = form.getlist("styles[]")
    
    # Construct Embed
    embed = {
        "title": title,
        "description": description,
        "color": color
    }
    if image_url:
        embed["image"] = {"url": image_url}
        
    # Construct Components
    components = []
    
    # Discord allows max 5 buttons per row. max 5 rows.
    # We will chunk into rows of 5.
    current_row = {"type": 1, "components": []}
    
    for i in range(len(roles)):
        label = labels[i] if len(labels) > i else "Role"
        emoji = emojis[i] if len(emojis) > i else None
        role_id = roles[i]
        style = int(styles[i]) if len(styles) > i else 1 # 1=Primary(Blurple)
        
        button = {
            "type": 2, # Button
            "style": style,
            "label": label[:80], # Max 80 chars
            "custom_id": f"rr:{role_id}"
        }
        
        if emoji and emoji.strip():
            emoji_str = emoji.strip()
            # Check for custom emoji format: <a:name:id> or <:name:id>
            if emoji_str.startswith('<') and emoji_str.endswith('>'):
                # Extract components
                try:
                    # Remove < and >
                    content = emoji_str[1:-1]
                    # Split by :
                    parts = content.split(':')
                    if len(parts) == 3:
                        # Format: animated:name:id
                        button["emoji"] = {
                            "name": parts[1],
                            "id": parts[2],
                            "animated": parts[0] == 'a'
                        }
                    else:
                        # Fallback or invalid, try just name?
                        button["emoji"] = {"name": emoji_str}
                except:
                     button["emoji"] = {"name": emoji_str}
            else:
                 # Standard unicode emoji
                 button["emoji"] = {"name": emoji_str}
            
        current_row["components"].append(button)
        
        if len(current_row["components"]) >= 5:
            components.append(current_row)
            current_row = {"type": 1, "components": []}
            
    if current_row["components"]:
        components.append(current_row)
        
    # Send Request
    url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "embeds": [embed],
        "components": components
    }
    
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code not in (200, 201):
             logger.error(f"RR Create Error: {resp.text}")
             raise HTTPException(status_code=500, detail=f"Discord API Error: {resp.text}")

    return RedirectResponse(f"/server/{guild_id}/reaction-roles", status_code=303)


@app.get("/server/{guild_id}/announcements", response_class=HTMLResponse)
async def server_announcements(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Announcement drafting page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id)
        
        if "admin_guilds" in user:
             if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            guilds = await oauth.get_user_guilds(user["access_token"])
            if not any(int(g["id"]) == guild_id for g in guilds):
                 raise HTTPException(status_code=403, detail="Access denied")
                
        channels = await fetch_guild_channels(guild_id)
        
        return templates.TemplateResponse(
            "announcements.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "channels": channels,
                "config": Config
            }
        )
    except Exception as e:
        logger.error(f"Announcements page error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load page")


@app.post("/server/{guild_id}/webhooks/create")
async def create_webhook(
    guild_id: int,
    session_token: str = Cookie(None),
    channel_id: int = Form(None),
    name: str = Form(...),
    webhook_url: str = Form(None),
    action: str = Form("create")
):
    """Create or import a webhook."""
    user = require_auth(session_token)
    
    from bot.database import Webhook as WebhookModel
    session = db.get_session()
    
    try:
        final_url = webhook_url
        
        if action == "create" and channel_id:
            url = f"https://discord.com/api/v10/channels/{channel_id}/webhooks"
            headers = {
                "Authorization": f"Bot {Config.DISCORD_TOKEN}",
                "Content-Type": "application/json"
            }
            payload = {"name": name}
            
            async with httpx.AsyncClient() as client:
                resp = await client.post(url, headers=headers, json=payload)
                if resp.status_code not in (200, 201):
                     raise HTTPException(status_code=500, detail=f"Discord API Error: {resp.text}")
                
                webhook_data = resp.json()
                final_url = webhook_data["url"]
        
        elif action == "import" and webhook_url:
            final_url = webhook_url
            
        if final_url:
            new_wh = WebhookModel(
                guild_id=guild_id,
                name=name,
                webhook_url=final_url
            )
            session.add(new_wh)
            session.commit()
            
    except Exception as e:
        logger.error(f"Error saving webhook: {e}")
        raise HTTPException(status_code=500, detail="Failed to save webhook")
    finally:
        session.close()

    return RedirectResponse(f"/server/{guild_id}/webhooks", status_code=303)


@app.post("/server/{guild_id}/webhooks/delete")
async def delete_webhook(
    guild_id: int,
    session_token: str = Cookie(None),
    webhook_id: int = Form(...)
):
    """Delete a webhook from DB."""
    user = require_auth(session_token)
    
    from bot.database import Webhook as WebhookModel
    session = db.get_session()
    try:
        wh = session.query(WebhookModel).filter_by(id=webhook_id, guild_id=guild_id).first()
        if wh:
            session.delete(wh)
            session.commit()
    finally:
        session.close()
        
    return RedirectResponse(f"/server/{guild_id}/webhooks", status_code=303)


@app.post("/server/{guild_id}/announcements/send")
async def send_announcement(
    guild_id: int,
    session_token: str = Cookie(None),
    channel_id: int = Form(...),
    title: str = Form(...),
    message: str = Form(...),
    image_url: str = Form(None),
    color: str = Form("#fef08a"),
    footer: str = Form(None),
    mention: str = Form("none")
):
    """Send announcement via REST."""
    user = require_auth(session_token)
    
    # Construct Embed
    embed = {
        "title": title,
        "description": message,
        "color": int(color.lstrip('#'), 16),
        "footer": {"text": footer or f"Posted by Dashboard User"}
    }

    if image_url:
        embed["image"] = {"url": image_url}
        
    content = ""
    if mention == "everyone":
        content = "@everyone"
    elif mention == "here":
        content = "@here"
        
    url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {"embeds": [embed]}
    if content:
        payload["content"] = content
    
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code not in (200, 201):
             raise HTTPException(status_code=500, detail=f"Discord API Error: {resp.text}")

    return RedirectResponse(f"/server/{guild_id}", status_code=303)


@app.post("/server/{guild_id}/giveaways/create")
async def create_giveaway_dash(
    guild_id: int,
    session_token: str = Cookie(None),
    channel_id: int = Form(...),
    prize: str = Form(...),
    duration: str = Form(...),
    duration: str = Form(...),
    winners: int = Form(1),
    image_url: str = Form(None),
    color: str = Form("#fef08a")
):
    """Create giveaway via Dashboard."""
    from datetime import datetime
    from bot.utils.helpers import parse_duration
    
    user = require_auth(session_token)
    
    delta = parse_duration(duration)
    if not delta:
         raise HTTPException(status_code=400, detail="Invalid duration")
         
    end_time = datetime.utcnow() + delta
    
    # Send Embed
    embed = {
        "title": "🎉 GIVEAWAY 🎉",
        "description": f"**Prize:** {prize}\n**Click the button below to enter!**\n\n**Winners:** {winners}\n**Ends:** <t:{int(end_time.timestamp())}:R>",
        "color": int(color.lstrip('#'), 16)
    }
    if image_url:
        embed["image"] = {"url": image_url}
    
    url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # Add Button Component
    components = [
        {
            "type": 1, # Action Row
            "components": [
                {
                    "type": 2, # Button
                    "style": 3, # Success (Green)
                    "label": "Enter",
                    "emoji": {"name": "🎉"},
                    "custom_id": "giveaway_join"
                },
                {
                   "type": 2,
                   "style": 2, # Secondary (Grey)
                   "label": "View Giveaway",
                   "custom_id": "giveaway_view",
                   "disabled": True
                }
            ]
        }
    ]
    
    payload = {"embeds": [embed], "components": components}
    
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code not in (200, 201):
             raise HTTPException(status_code=500, detail=f"Discord API Error: {resp.text}")
        
        msg_data = resp.json()
        msg_id = msg_data["id"]
        
        msg_data = resp.json()
        msg_id = msg_data["id"]
        
        # Add "Enter" Button (Requires interaction endpoint or running bot logic)
        # Since we are using REST, we can't easily add components with callbacks without a bot instance interaction.
        # However, the bot is running in 'startup_event'. Any persistent view needs to be handled by the bot code.
        # For now, we will add a Button Component to the message payload above.
        
        # But wait, we already sent the message. Let's update it with components or send with components.
        # Updating logic to include components in initial payload.
        
        # NOTE: WE CANNOT EASILY ADD BUTTON CALLBACKS VIA REST API ONLY.
        # The bot needs to be running and listening for interactions.
        # Since 'startup_event' runs the bot, it will be online.
        # We need to use a 'custom_id' that the bot recognizes (e.g. 'giveaway_enter').

        pass # Button is added in the payload correction below
        
        # DB Insert
        from bot.database import Giveaway
        session = db.get_session()
        try:
            new_g = Giveaway(
                guild_id=guild_id,
                channel_id=channel_id,
                message_id=int(msg_id),
                prize=prize,
                winner_count=winners,
                message_id=int(msg_id),
                prize=prize,
                winner_count=winners,
                image_url=image_url if image_url else None,
                color=color,
                end_time=end_time,
                created_by=int(user["id"])
            )
            session.add(new_g)
            session.commit()
        finally:
            session.close()

    return RedirectResponse(f"/server/{guild_id}/giveaways", status_code=303)


import asyncio
from bot.main import ModBot

@app.on_event("startup")
async def startup_event():
    """Run tasks on application startup."""
    logger.info("Application starting up...")
    
    # Start Discord Bot in the same loop
    logger.info("[STARTUP] Initializing Discord Bot...")
    try:
        bot = ModBot()
        # Store bot instance on app state if needed later
        app.state.bot = bot
        # Run bot in background task
        asyncio.create_task(bot.start(Config.DISCORD_TOKEN))
        logger.info("[STARTUP] Bot task created.")
    except Exception as e:
        logger.error(f"[STARTUP] Failed to start bot: {e}")

    # Run database migration
    try:
        logger.info("[MIGRATION] Checking database schema...")
        from sqlalchemy import text
        session = db.get_session()
        try:
            # Check for image_url column in giveaways
            try:
                session.execute(text("SELECT image_url FROM giveaways LIMIT 1"))
                logger.info("[MIGRATION] ✓ image_url column already exists.")
            except Exception:
                session.rollback()
                logger.info("[MIGRATION] Adding image_url column to giveaways...")
                try:
                    session.execute(text("ALTER TABLE giveaways ADD COLUMN image_url TEXT"))
                    session.commit()
                    logger.info("[MIGRATION] ✓ Successfully added image_url column.")
                except Exception as e:
                    logger.error(f"[MIGRATION] Failed to add column: {e}")
                    session.rollback()
            
            # Check for auto_bot_role_id in guild_settings (if we ever decide to add it back)
            # preventing future errors with existing code
            try:
                session.execute(text("SELECT auto_bot_role_id FROM guild_settings LIMIT 1"))
                logger.info("[MIGRATION] ✓ auto_bot_role_id column already exists.")
            except Exception:
                session.rollback()
                logger.info("[MIGRATION] Adding auto_bot_role_id column to guild_settings...")
                try:
                    session.execute(text("ALTER TABLE guild_settings ADD COLUMN auto_bot_role_id BIGINT"))
                    session.commit()
                    logger.info("[MIGRATION] ✓ Successfully added auto_bot_role_id column.")
                except Exception as e:
                    logger.error(f"[MIGRATION] Failed to add auto_bot_role_id column: {e}")
                    session.rollback()
            

            # Check for Color in Giveaways
            try:
                session.execute(text("SELECT color FROM giveaways LIMIT 1"))
                logger.info("[MIGRATION] ✓ giveaways.color column already exists.")
            except Exception:
                session.rollback()
                logger.info("[MIGRATION] Adding color column to giveaways...")
                try:
                    session.execute(text("ALTER TABLE giveaways ADD COLUMN color VARCHAR(10) DEFAULT '#fef08a'"))
                    session.commit()
                    logger.info("[MIGRATION] ✓ Successfully added color column to giveaways.")
                except Exception as e:
                    logger.error(f"[MIGRATION] Failed to add color column: {e}")
                    session.rollback()

            # Check for Entrants in Giveaways
            try:
                session.execute(text("SELECT entrants FROM giveaways LIMIT 1"))
                logger.info("[MIGRATION] ✓ giveaways.entrants column already exists.")
            except Exception:
                session.rollback()
                logger.info("[MIGRATION] Adding entrants column to giveaways...")
                try:
                    session.execute(text("ALTER TABLE giveaways ADD COLUMN entrants TEXT DEFAULT '[]'"))
                    session.commit()
                    logger.info("[MIGRATION] ✓ Successfully added entrants column to giveaways.")
                except Exception as e:
                    logger.error(f"[MIGRATION] Failed to add entrants column: {e}")
                    session.rollback()

            # Check for Welcome Embed Color in GuildSettings
            try:
                session.execute(text("SELECT welcome_embed_color FROM guild_settings LIMIT 1"))
                logger.info("[MIGRATION] ✓ guild_settings.welcome_embed_color column already exists.")
            except Exception:
                session.rollback()
                logger.info("[MIGRATION] Adding welcome_embed_color column to guild_settings...")
                try:
                    session.execute(text("ALTER TABLE guild_settings ADD COLUMN welcome_embed_color VARCHAR(10) DEFAULT '#fef08a'"))
                    session.commit()
                    logger.info("[MIGRATION] ✓ Successfully added welcome_embed_color column to guild_settings.")
                except Exception as e:
                    logger.error(f"[MIGRATION] Failed to add welcome_embed_color column: {e}")
                    session.rollback()
            
            # Check for Custom Commands schema updates
            try:
                session.execute(text("SELECT image_url FROM custom_commands LIMIT 1"))
                logger.info("[MIGRATION] ✓ custom_commands.image_url column already exists.")
            except Exception:
                session.rollback()
                logger.info("[MIGRATION] Adding image_url and send_as_embed to custom_commands...")
                try:
                    session.execute(text("ALTER TABLE custom_commands ADD COLUMN image_url TEXT"))
                    session.execute(text("ALTER TABLE custom_commands ADD COLUMN send_as_embed BOOLEAN DEFAULT FALSE"))
                    session.commit()
                    logger.info("[MIGRATION] ✓ Successfully updated custom_commands schema.")
                except Exception as e:
                    logger.error(f"[MIGRATION] Failed to update custom_commands schema: {e}")
                    session.rollback()

        finally:
            session.close()
    except Exception as e:
        logger.error(f"[MIGRATION] Global migration error: {e}")

    # Ensure tables exist
    db.create_tables()

def main():
    """Run the dashboard locally."""
    import uvicorn
    uvicorn.run("dashboard.main:app", host="0.0.0.0", port=Config.PORT, reload=True)
    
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
