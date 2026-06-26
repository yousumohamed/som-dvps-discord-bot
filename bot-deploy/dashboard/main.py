"""
Main dashboard application using FastAPI.
"""

from fastapi import FastAPI, Request, HTTPException, Form, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn
import sys
import time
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


@app.get("/health", include_in_schema=False)
@app.head("/health", include_in_schema=False)
async def health_check():
    """Health check endpoint for uptime checks and platform probes."""
    return {
        "status": "ok",
        "service": "som-dvps-dashboard",
        "version": app.version,
    }

# Setup templates
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

# Setup static files
static_path = Path(__file__).parent / "static"
static_path.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

# Mount public directory for Vercel emulation (favicons)
public_path = Path(__file__).parent.parent / "public"

@app.get("/favicon.ico", include_in_schema=False)
async def favicon_ico():
    return FileResponse(public_path / "favicon.ico")

@app.get("/favicon.jpeg", include_in_schema=False)
async def favicon_jpeg():
    return FileResponse(public_path / "favicon.jpeg")

@app.get("/apple-touch-icon.png", include_in_schema=False)
async def apple_touch_icon():
    return FileResponse(public_path / "apple-touch-icon.png")


@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Custom 404 page."""
    return templates.TemplateResponse(
        request, "404.html", context={"user": get_current_user(request.cookies.get("session_token"))},
        status_code=404
    )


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
    
    # Update last visit time & check admin status
    try:
        db_user = db.update_dashboard_user(
            user_id=int(user["id"]),
            username=user["username"],
            avatar=user.get("avatar", "")
        )
        user["is_admin"] = bool(str(user["id"]) in Config.ADMIN_IDS) or bool(db_user and getattr(db_user, 'is_admin', False))
    except Exception:
        # Don't fail request if tracking fails
        user["is_admin"] = str(user["id"]) in Config.ADMIN_IDS
        
    return user


def track_dashboard_action(user: dict, action: str, details: str = None, request: Request = None):
    """Helper to quickly log user actions in the dashboard."""
    try:
        ip_address = request.client.host if request and request.client else None
        db.log_dashboard_action(
            user_id=int(user["id"]),
            username=user["username"],
            action=action,
            details=details,
            ip_address=ip_address
        )
    except Exception as e:
        logger.error(f"Failed to track action {action}: {e}")



async def fetch_guild_info(guild_id: int, with_counts: bool = False):
    """Fetch guild info using Bot Token."""
    url = f"https://discord.com/api/v10/guilds/{guild_id}"
    params = {"with_counts": "true"} if with_counts else {}
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, params=params)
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


# Simple in-memory cache for bot guilds list (60-second TTL)
# Avoids hammering Discord API on every /dashboard page load
_bot_guilds_cache: dict = {"data": set(), "ts": 0.0}

async def fetch_bot_guilds():
    """Fetch all guilds the bot is currently in (cached for 60s)."""
    global _bot_guilds_cache
    if time.time() - _bot_guilds_cache["ts"] < 60:
        return _bot_guilds_cache["data"]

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
                result = {int(g["id"]) for g in guilds}
                _bot_guilds_cache = {"data": result, "ts": time.time()}
                return result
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
@app.head("/", response_class=HTMLResponse)
async def index(request: Request, session_token: str = Cookie(None)):
    """Home page."""
    user = get_current_user(session_token)
    
    return templates.TemplateResponse(
        request, "index.html", context={
            "user": user,
            "config": Config
        }
    )


@app.get("/terms", response_class=HTMLResponse)
async def terms_page(request: Request, session_token: str = Cookie(None)):
    """Terms of Service page."""
    user = get_current_user(session_token)
    return templates.TemplateResponse(
        request, "terms.html", context={
            "user": user,
            "config": Config
        }
    )


@app.get("/privacy", response_class=HTMLResponse)
async def privacy_page(request: Request, session_token: str = Cookie(None)):
    """Privacy Policy page."""
    user = get_current_user(session_token)
    return templates.TemplateResponse(
        request, "privacy.html", context={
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
        
        # Log Dashboard Visit
        try:
            db.update_dashboard_user(
                user_id=int(user_info["id"]),
                username=f"{user_info['username']}",
                avatar=user_info.get("avatar", "")
            )
        except Exception as e:
            logger.error(f"Failed to log user visit: {e}")
        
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
        request, "docs_introduction.html", context={
            "config": Config,
            "active_page": "introduction"
        }
    )


@app.get("/docs/setup", response_class=HTMLResponse)
async def docs_setup(request: Request):
    """Documentation - Setup page."""
    return templates.TemplateResponse(
        request, "docs_setup.html", context={
            "config": Config,
            "active_page": "setup"
        }
    )


@app.get("/docs/moderation", response_class=HTMLResponse)
async def docs_moderation(request: Request):
    """Documentation - Moderation page."""
    return templates.TemplateResponse(
        request, "docs_moderation.html", context={
            "config": Config,
            "active_page": "moderation"
        }
    )


@app.get("/docs/welcome", response_class=HTMLResponse)
async def docs_welcome(request: Request):
    """Documentation - Welcome Messages page."""
    return templates.TemplateResponse(
        request, "docs_welcome.html", context={
            "config": Config,
            "active_page": "welcome"
        }
    )


@app.get("/docs/giveaways", response_class=HTMLResponse)
async def docs_giveaways(request: Request):
    """Documentation - Giveaways page."""
    return templates.TemplateResponse(
        request, "docs_giveaways.html", context={
            "config": Config,
            "active_page": "giveaways"
        }
    )


@app.get("/docs/roles", response_class=HTMLResponse)
async def docs_roles(request: Request):
    """Documentation - Reaction Roles page."""
    return templates.TemplateResponse(
        request, "docs_roles.html", context={
            "config": Config,
            "active_page": "roles"
        }
    )


@app.get("/docs/webhooks", response_class=HTMLResponse)
async def docs_webhooks(request: Request):
    """Documentation - Webhooks page."""
    return templates.TemplateResponse(
        request, "docs_webhooks.html", context={
            "config": Config,
            "active_page": "webhooks"
        }
    )


@app.get("/docs/ai-chatbot", response_class=HTMLResponse)
async def docs_ai_chatbot(request: Request):
    """Documentation - AI Chatbot page."""
    return templates.TemplateResponse(
        request, "docs_ai_chatbot.html", context={
            "config": Config,
            "active_page": "ai-chatbot"
        }
    )


@app.get("/docs", response_class=HTMLResponse)
async def docs_redirect():
    """Redirect /docs to /docs/introduction."""
    return RedirectResponse("/docs/introduction")


@app.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request, session_token: str = Cookie(None)):
    """Super Admin Dashboard (Owner Only)."""
    try:
        user = require_auth(session_token)
        
        # Verify Admin access
        if not user.get("is_admin"):
            raise HTTPException(status_code=403, detail="Admin access restricted to Bot Admins")
            
        # 1. Fetch live bot guilds
        bot_guilds_ids = await fetch_bot_guilds()
        
        # 2. Fetch DB known guilds
        db_guild_ids = set()
        settings_list = []
        try:
            # We can't use db.session directly here easily due to my previous monkeypatching 
            # let's rely on standard calls or minimal session
            # Actually, `fetch_bot_guilds` is async and light.
            # Getting IDs from DB:
            session = db.get_session()
            results = session.query(GuildSettings.guild_id).all()
            db_guild_ids = {str(r[0]) for r in results}
            session.close()
        except Exception as e:
            logger.error(f"DB Error in admin: {e}")

        # 3. Fetch Details for Top 50 Guilds (by ID for now, or just list)
        # In a real app with sharding, this is complex. Here we brute force.
        detailed_guilds = []
        
        import asyncio
        tasks = []
        # Prioritize guilds we are in
        target_ids = list(bot_guilds_ids)[:50] 
        
        for gid in target_ids:
            tasks.append(fetch_guild_info(gid, with_counts=True))
            
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for res in results:
                if isinstance(res, dict):
                    detailed_guilds.append({
                        "id": res.get("id"),
                        "name": res.get("name"),
                        "icon": res.get("icon"),
                        "owner_id": res.get("owner_id"),
                        "member_count": res.get("approximate_member_count", 0)
                    })
        
        # Sort by member count desc
        detailed_guilds.sort(key=lambda x: x["member_count"], reverse=True)
        
        # 4. Fetch Dashboard Users
        dashboard_users = db.get_dashboard_users()
        
        # 5. Compile Stats
        global_stats = {
            "total_guilds": len(bot_guilds_ids),
            "total_users": sum(g["member_count"] for g in detailed_guilds), # Approximation
            "db_guilds": len(db_guild_ids),
            "total_visitors": len(dashboard_users),
            "top_visitor": dashboard_users[0] if dashboard_users else None
        }

        return templates.TemplateResponse(
            request, "admin_dashboard.html", context={
                "user": user,
                "config": Config,
                "detailed_guilds": detailed_guilds,
                "global_stats": global_stats,
                "db_guild_ids": db_guild_ids,
                "dashboard_users": dashboard_users
            }
        )

    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout")
        raise e
    except Exception as e:
        logger.error(f"Admin Dashboard Error: {e}")
        # Show traceback in dev
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Admin Dashboard Failed")
        

@app.post("/admin/users/{target_user_id}/toggle-admin")
async def toggle_dashboard_admin(
    target_user_id: int,
    is_admin: str = Form(...),
    session_token: str = Cookie(None)
):
    """Toggle a dashboard user's admin status. Restricted to the absolute Owner."""
    try:
        user = require_auth(session_token)
        
        # Handle string booleans perfectly
        is_admin_bool = is_admin.lower() in ["true", "1", "yes", "on"]
        
        # Verify access: ONLY the owner can give/remove admin permissions
        if str(user["id"]) != str(Config.OWNER_ID):
            return JSONResponse({"status": "error", "message": "Only the bot owner can assign admin permissions"}, status_code=403)
            
        success = db.set_user_admin(target_user_id, is_admin_bool)
        if success:
            action_verb = "Granted" if is_admin_bool else "Revoked"
            # Try to get the target user's username for a friendly log message
            target_db_user = db.get_dashboard_user(target_user_id)
            target_label = target_db_user.username if target_db_user else f"User ID {target_user_id}"
            track_dashboard_action(user, "Toggled Admin Permission", f"{action_verb} admin privileges for @{target_label} (ID: {target_user_id})")
            return JSONResponse({"status": "success", "user_id": target_user_id, "is_admin": is_admin})
        else:
            return JSONResponse({"status": "error", "message": "Failed to update user in DB"}, status_code=500)
    except Exception as e:
        logger.error(f"Failed to toggle admin: {e}")
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@app.get("/admin/logs", response_class=HTMLResponse)
async def admin_action_logs(request: Request, session_token: str = Cookie(None)):
    """View the dashboard action audit logs (Owner ONLY)."""
    try:
        user = require_auth(session_token)
        
        # OWNER ONLY — admins cannot see this
        if str(user["id"]) != str(Config.OWNER_ID):
            raise HTTPException(status_code=403, detail="Audit logs are restricted to the bot owner only")
            
        logs = db.get_dashboard_logs(limit=200)

        return templates.TemplateResponse(
            request, "admin_logs.html", context={
                "user": user,
                "config": Config,
                "logs": logs
            }
        )
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout")
        raise e
    except Exception as e:
        logger.error(f"Admin Logs Error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load logs")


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
        
        # Admin Stats (Global) - Only for Admins
        admin_stats = None
        if user.get("is_admin"):
            try:
                # Try to use app.state.bot first (if shared process)
                if hasattr(app.state, "bot") and app.state.bot.guilds:
                    total_guilds = len(app.state.bot.guilds)
                    total_users = sum(g.member_count for g in app.state.bot.guilds)
                else:
                    # Fallback to API calls (if separate process)
                    import asyncio
                    total_guilds = len(bot_guilds)
                    # We skip live-fetching member counts for 50 guilds here to avoid Vercel timeouts & rate limits.
                    # It was causing the dashboard to hang or reload for the owner.
                    total_users = "Check /admin" 
                
                admin_stats = {
                    "total_guilds": total_guilds,
                    "total_users": f"{total_users:,}" if isinstance(total_users, (int, float)) else total_users
                }
            except Exception as e:
                logger.error(f"Failed to calculate admin stats: {e}")

        return templates.TemplateResponse(
            request, "dashboard.html", context={
                "user": user,
                "guilds": admin_guilds,
                "bot_guilds": bot_guilds,
                "admin_stats": admin_stats,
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


@app.post("/server/{guild_id}/toggle-feature")
async def toggle_feature(
    request: Request,
    guild_id: int,
    feature: str = Form(...),
    enabled: str = Form(...),
    session_token: str = Cookie(None)
):
    """Toggle a server feature via AJAX."""
    try:
        user = require_auth(session_token)
        # Verify admin access (simplified check, real app should be robust)
        if "admin_guilds" in user and guild_id not in user["admin_guilds"]:
             # If cookie admin_guilds is missing or stale, fetch fresh
             pass 

        is_enabled = enabled.lower() == "true"
        
        updates = {}
        if feature == "welcome_enabled":
            updates["welcome_enabled"] = is_enabled
        elif feature == "anti_spam_enabled":
            updates["anti_spam_enabled"] = is_enabled
            updates["anti_link_enabled"] = is_enabled # Link them for now as per UI


        else:
            return JSONResponse({"status": "error", "message": "Invalid feature"}, status_code=400)
            
        db.update_guild_settings(guild_id, **updates)
        
        return JSONResponse({"status": "success", "feature": feature, "enabled": is_enabled})
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Toggle feature error: {e}")
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@app.post("/server/{guild_id}/announcements/send")
async def send_announcement(
    request: Request,
    guild_id: int,
    title: str = Form(...),
    message: str = Form(...),
    channel_id: int = Form(...),
    mention: str = Form("none"),
    color: str = Form("#fef08a"),
    image_url: str = Form(None),
    footer: str = Form(None),
    session_token: str = Cookie(None)
):
    """Handle announcement submission."""
    user = require_auth(session_token)
    
    # Context to return
    context = {
        "user": user,
        "guild": await fetch_guild_info(guild_id),
        "channels": await fetch_guild_channels(guild_id),
        "config": Config,
        "success": False,
        "error": None,
        # Return submitted values
        "form_data": {
            "title": title,
            "message": message,
            "channel_id": channel_id,
            "mention": mention,
            "color": color,
            "image_url": image_url,
            "footer": footer
        }
    }

    try:
        # Convert color hex to int
        color_int = int(color.lstrip('#'), 16) if color else Config.EMBED_COLOR
        
        # Determine mention
        mention_str = ""
        if mention == "everyone":
            mention_str = "@everyone"
        elif mention == "here":
            mention_str = "@here"
            
        # Construct content
        content = mention_str if mention_str else None
        
        # Create embed dict for Bot
        embed_data = {
            "title": title,
            "description": message,
            "color": color_int,
        }
        if image_url:
            embed_data["image"] = {"url": image_url}
        if footer:
            embed_data["footer"] = {"text": footer}
            

        # Option A: Use Discord API directly (Reliable for separate processes)
        api_url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
        headers = {
            "Authorization": f"Bot {Config.DISCORD_TOKEN}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "embeds": [embed_data]
        }
        if content:
            payload["content"] = content
            
        async with httpx.AsyncClient() as client:
            response = await client.post(api_url, headers=headers, json=payload)
            if response.status_code not in (200, 201):
                 raise Exception(f"Discord API Error: {response.text}")
                 
        context["success"] = True
        
    except Exception as e:
        logger.error(f"Announcement failed: {e}")
        context["error"] = str(e)

    return templates.TemplateResponse(request, "announcements.html", context=context)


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
            request, "server.html", context={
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
    request: Request,
    guild_id: int,
    session_token: str = Cookie(None)
):
    """Update server settings."""
    user = require_auth(session_token)
    
    try:
        form_data = await request.form()
        current_settings = db.get_guild_settings(guild_id)
        
        # Determine if we are updating security or welcome based on an identifiable field in the form
        # Security form has anti_spam_enabled/anti_link_enabled (but they might be missing if unchecked!)
        # Provide a hidden field in forms: <input type="hidden" name="form_type" value="security">
        form_type = form_data.get("form_type", "security")
        
        if form_type == "security":
            updates = {
                "anti_spam_enabled": form_data.get("anti_spam_enabled") is not None,
                "anti_link_enabled": form_data.get("anti_link_enabled") is not None,
                # Retain old welcome settings
                "welcome_enabled": current_settings.welcome_enabled,
                "welcome_channel_id": current_settings.welcome_channel_id,
                "welcome_message": current_settings.welcome_message,
                "welcome_image_url": current_settings.welcome_image_url,
                "welcome_embed_color": current_settings.welcome_embed_color,
            }
        else:
            w_channel_id = form_data.get("welcome_channel_id")
            updates = {
                "welcome_enabled": form_data.get("welcome_enabled") is not None,
                "welcome_channel_id": int(w_channel_id) if w_channel_id and w_channel_id.isdigit() else None,
                "welcome_message": form_data.get("welcome_message") or None,
                "welcome_image_url": form_data.get("welcome_image_url") or None,
                "welcome_embed_color": form_data.get("welcome_embed_color") or "#fef08a",
                # Retain old security settings
                "anti_spam_enabled": current_settings.anti_spam_enabled,
                "anti_link_enabled": current_settings.anti_link_enabled,
            }
        
        # Update settings
        db.update_guild_settings(
            guild_id=guild_id,
            **updates
        )
        
        logger.info(f"Settings updated for guild {guild_id} by user {user['id']}")
        track_dashboard_action(user, "Updated Server Settings", f"Guild ID: {guild_id} | Type: {form_type}")
        
        # Redirect back to the requested form
        if form_type == "welcome":
            return RedirectResponse(f"/server/{guild_id}/welcome", status_code=303)
        
        return RedirectResponse(f"/server/{guild_id}", status_code=303)
        
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout", status_code=303)
        raise e
    except Exception as e:
        logger.error(f"Update settings error: {e}")
        raise HTTPException(status_code=500, detail="Failed to update settings")


@app.get("/server/{guild_id}/welcome", response_class=HTMLResponse)
async def welcome_settings(
    request: Request,
    guild_id: int,
    session_token: str = Cookie(None)
):
    """Welcome messages settings page."""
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
        
        # Fetch guild info for display
        guild = await fetch_guild_info(guild_id)
        if not guild:
             raise HTTPException(status_code=404, detail="Guild not found or bot not in guild")
        
        # Get guild settings
        settings = db.get_guild_settings(guild_id)
        # Fetch text channels for select box
        channels = await fetch_guild_channels(guild_id)
        
        return templates.TemplateResponse(
            request, "welcome.html", context={
                "user": user,
                "guild": guild,
                "settings": settings,
                "channels": channels,
                "config": Config
            }
        )
        
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout")
        raise e
    except Exception as e:
        logger.error(f"Welcome settings error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load welcome settings")


@app.get("/server/{guild_id}/ai-settings", response_class=HTMLResponse)
async def ai_settings(
    request: Request,
    guild_id: int,
    session_token: str = Cookie(None)
):
    """AI Chatbot settings page."""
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
        
        # Fetch guild info for display
        guild = await fetch_guild_info(guild_id)
        if not guild:
             raise HTTPException(status_code=404, detail="Guild not found or bot not in guild")
        
        # Get guild settings
        settings = db.get_guild_settings(guild_id)
        # Fetch text channels for select box
        channels = await fetch_guild_channels(guild_id)
        
        return templates.TemplateResponse(
            request, "ai_settings.html", context={
                "user": user,
                "guild": guild,
                "settings": settings,
                "channels": channels,
                "config": Config
            }
        )
        
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout")
        raise
    except Exception as e:
        logger.error(f"AI settings error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load AI settings")


@app.post("/server/{guild_id}/ai-settings/update")
async def update_ai_settings(
    request: Request,
    guild_id: int,
    session_token: str = Cookie(None)
):
    """Update AI Chatbot settings."""
    user = require_auth(session_token)
    
    try:
        # Read raw form — HTML checkboxes only POST when checked (no 'false' value)
        form = await request.form()
        
        # Booleans: present in form = True, missing = False
        ai_enabled = form.get("ai_enabled") == "true"
        ai_memory_enabled = form.get("ai_memory_enabled") == "true"
        
        # Channel ID
        ai_channel_id = form.get("ai_channel_id", "").strip()
        ai_channel_int = int(ai_channel_id) if ai_channel_id and ai_channel_id.isdigit() else None
        
        # Model — fallback to safe free model if blank
        ai_model = form.get("ai_model", "").strip() or "mistralai/mistral-7b-instruct:free"
        
        # System prompt
        ai_system_prompt = form.get("ai_system_prompt", "You are a helpful and friendly AI assistant.").strip()
        
        # Memory limit
        try:
            ai_memory_limit = max(1, min(int(form.get("ai_memory_limit", 10)), 50))
        except (ValueError, TypeError):
            ai_memory_limit = 10

        # Verify access
        if "admin_guilds" in user:
            if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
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
            ai_enabled=ai_enabled,
            ai_channel_id=ai_channel_int,
            ai_model=ai_model,
            ai_system_prompt=ai_system_prompt,
            ai_memory_enabled=ai_memory_enabled,
            ai_memory_limit=ai_memory_limit
        )
        
        logger.info(f"AI Settings updated for guild {guild_id} by user {user['id']} | enabled={ai_enabled} | model={ai_model} | channel={ai_channel_int}")
        track_dashboard_action(user, "Updated AI Settings", f"Guild ID: {guild_id} | Enabled: {ai_enabled} | Model: {ai_model}")
        return RedirectResponse(f"/server/{guild_id}/ai-settings", status_code=303)
        
    except HTTPException as e:
        if e.status_code == 401:
            return RedirectResponse("/logout")
        raise e
    except Exception as e:
        logger.error(f"Settings update error: {e}")
        return RedirectResponse(f"/server/{guild_id}/ai-settings?error=update_failed", status_code=303)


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
            request, "webhooks.html", context={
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
            request, "reaction_roles.html", context={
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
        
        # ADMIN RESTRICTION
        if not user.get("is_admin"):
             raise HTTPException(status_code=403, detail="Custom Commands are restricted to bot admins.")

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
            request, "custom_commands.html", context={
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
    
    # ADMIN RESTRICTION
    if not user.get("is_admin"):
             raise HTTPException(status_code=403, detail="Custom Commands are restricted to bot admins.")
    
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
        
    track_dashboard_action(user, "Saved Custom Command", f"Guild ID: {guild_id} | Command: {name}")
    return RedirectResponse(f"/server/{guild_id}/custom-commands", status_code=303)


@app.post("/server/{guild_id}/custom-commands/delete")
async def delete_custom_command(
    guild_id: int,
    session_token: str = Cookie(None),
    command_id: int = Form(...)
):
    """Delete a custom command."""
    user = require_auth(session_token)
    
    # ADMIN RESTRICTION
    if not user.get("is_admin"):
             raise HTTPException(status_code=403, detail="Custom Commands are restricted to bot admins.")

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
    
    track_dashboard_action(user, "Deleted Custom Command", f"Guild ID: {guild_id} | Command ID: {command_id}")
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
            request, "autorole.html", context={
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
            request, "announcements.html", context={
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


@app.on_event("startup")
async def startup_event():
    """Run tasks on application startup."""
    logger.info("Dashboard application starting up...")

    # Run database migration
    try:
        logger.info("[MIGRATION] Checking database schema...")
        from sqlalchemy import text
        session = db.get_session()
        try:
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
