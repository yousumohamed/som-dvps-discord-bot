
@app.post("/server/{guild_id}/webhooks/create")
async def create_webhook(
    guild_id: int,
    session_token: str = Cookie(None),
    channel_id: int = Form(...),
    name: str = Form(...)
):
    """Create a webhook via dashboard."""
    user = require_auth(session_token)
    # Auth check (implied or copied)
    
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
        
        # Save to DB
        # from bot.database import Webhook as WebhookModel
        # This might require importing the model inside function to avoid circular imports if any, but top level is fine
        from bot.database import Webhook as WebhookModel
        
        db.get_session() # Ensures connection
        session = db.get_session()
        try:
            new_wh = WebhookModel(
                guild_id=guild_id,
                name=name,
                webhook_url=webhook_data["url"]
            )
            session.add(new_wh)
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
    footer: str = Form(None)
):
    """Send announcement via REST."""
    user = require_auth(session_token)
    
    # Construct Embed
    embed = {
        "title": title,
        "description": message,
        "color": Config.EMBED_COLOR.value if hasattr(Config.EMBED_COLOR, 'value') else 0xfef08a,
        "footer": {"text": footer or f"Posted by Dashboard User"}
    }
    if image_url:
        embed["image"] = {"url": image_url}
        
    url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {"embeds": [embed]}
    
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
    winners: int = Form(1)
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
        "description": f"**Prize:** {prize}\n**React with 🎉 to enter!**\n\n**Winners:** {winners}\n**Ends:** <t:{int(end_time.timestamp())}:R>",
        "color": 0xfef08a # Yellow
    }
    
    url = f"https://discord.com/api/v10/channels/{channel_id}/messages"
    headers = {
        "Authorization": f"Bot {Config.DISCORD_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {"embeds": [embed]}
    
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code not in (200, 201):
             raise HTTPException(status_code=500, detail=f"Discord API Error: {resp.text}")
        
        msg_data = resp.json()
        msg_id = msg_data["id"]
        
        # Add Reaction
        react_url = f"https://discord.com/api/v10/channels/{channel_id}/messages/{msg_id}/reactions/🎉/@me"
        await client.put(react_url, headers=headers)
        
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
                end_time=end_time,
                created_by=int(user["id"])
            )
            session.add(new_g)
            session.commit()
        finally:
            session.close()

    return RedirectResponse(f"/server/{guild_id}/giveaways", status_code=303)
