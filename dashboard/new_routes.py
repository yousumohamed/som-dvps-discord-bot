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

@app.get("/server/{guild_id}/giveaways", response_class=HTMLResponse)
async def server_giveaways(request: Request, guild_id: int, session_token: str = Cookie(None)):
    """Giveaway management page."""
    try:
        user = require_auth(session_token)
        guild = await fetch_guild_info(guild_id)
        
        if "admin_guilds" in user:
            if guild_id not in user["admin_guilds"]:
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
