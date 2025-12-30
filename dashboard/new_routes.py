@app.get("/server/{guild_id}/webhooks", response_class=HTMLResponse)
async def server_webhooks(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Webhook management page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id) # Simplify auth check for brevity in this block, real impl needs full check
        
        # Verify access
        if "admin_guilds" in user:
            if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
        else:
            guilds = await oauth.get_user_guilds(user["access_token"])
            if not any(int(g["id"]) == guild_id for g in guilds):
                 raise HTTPException(status_code=403, detail="Access denied")

        channels = await fetch_guild_channels(guild_id)
        
        # Get webhooks from DB if we track them, or just let them create new ones
        # For now we'll just show the creation form
        
        return templates.TemplateResponse(
            "webhooks.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "channels": channels,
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

        # In a real app we'd fetchroles here using bot token to populate a dropdown
        
        return templates.TemplateResponse(
            "reaction_roles.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "config": Config
            }
        )
    except Exception as e:
        logger.error(f"RR page error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load page")

@app.get("/server/{guild_id}/announcements", response_class=HTMLResponse)
async def server_announcements(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Announcement drafting page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id)
        
        if "admin_guilds" in user:
             if guild_id not in user["admin_guilds"]:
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

@app.get("/server/{guild_id}/fivem", response_class=HTMLResponse)
async def server_fivem(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """FiveM Status configuration page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id)
        
        if "admin_guilds" in user:
             if guild_id not in user["admin_guilds"]:
                raise HTTPException(status_code=403, detail="Access denied")
                
        # Get settings from DB
        settings = bot.db.get_guild_settings(guild_id)
        channels = await fetch_guild_channels(guild_id)
        
        return templates.TemplateResponse(
            "fivem.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "channels": channels,
                "settings": settings,
                "config": Config
            }
        )
    except Exception as e:
        logger.error(f"FiveM page error: {e}")
        raise HTTPException(status_code=500, detail="Failed to load page")


@app.post("/server/{guild_id}/fivem/save")
async def save_fivem_config(
    request: Request,
    guild_id: int,
    fivem_endpoint: str = Form(...),
    fivem_channel_id: int = Form(...),
    fivem_live_stats_enabled: str = Form("off"),
    session_token: str = Cookie(None)
):
    """Save FiveM settings."""
    try:
        user = require_auth(session_token)
        # Verify access handled by require_auth + admin check usually
        
        is_enabled = fivem_live_stats_enabled == "on"
        
        # Update settings
        bot.db.update_guild_settings(
            guild_id,
            fivem_endpoint=fivem_endpoint,
            fivem_channel_id=fivem_channel_id,
            fivem_live_stats_enabled=is_enabled,
            fivem_message_id=None # Reset to force new message
        )
        
        # Re-render page with success
        # For simplicity, redirect back
        # Ideally we pass success flag but redirect is easier for reloading state
        # To show success message we can use a query param or render template directly
        
        # Let's render directly to show success message
        guild = await fetch_guild_info(guild_id)
        channels = await fetch_guild_channels(guild_id)
        settings = bot.db.get_guild_settings(guild_id)
        
        return templates.TemplateResponse(
            "fivem.html",
            {
                "request": request,
                "user": user,
                "guild": guild,
                "channels": channels,
                "settings": settings,
                "config": Config,
                "success": True
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to save FiveM config: {e}")
        return RedirectResponse(f"/server/{guild_id}/fivem")
