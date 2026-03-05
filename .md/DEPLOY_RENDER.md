# Deploy Discord Bot to Render.com (Free)

## Why Render?
- **Free tier available** for background workers (Discord bots)
- Keeps your bot running 24/7
- Easy deployment from GitHub
- No credit card required for free tier

## Prerequisites
- Your code is pushed to GitHub (✅ you already have this)
- A Render.com account (free to create)

## Step-by-Step Deployment

### 1. Create Render Account
1. Go to https://render.com
2. Sign up with GitHub (easiest option)
3. Authorize Render to access your repositories

### 2. Create a New Web Service
1. Click **"New +"** button
2. Select **"Background Worker"** (NOT Web Service)
3. Connect your `Python-discord-bot` repository

### 3. Configure the Service

**Basic Settings:**
- **Name:** `som-dvps-bot` (or any name you like)
- **Region:** Choose closest to you
- **Branch:** `main`
- **Runtime:** `Python 3`

**Build Command:**
```bash
pip install -r requirements.txt
```

**Start Command:**
```bash
python -m bot.main
```

### 4. Add Environment Variables
Click **"Advanced"** and add these environment variables:

```
DISCORD_TOKEN=your_token_here
DISCORD_CLIENT_ID=your_client_id
DISCORD_CLIENT_SECRET=your_client_secret
OWNER_ID=your_discord_user_id
DATABASE_URL=your_supabase_connection_string
GUILD_ID=your_test_guild_id (optional)
```

**Important:** Copy these values from your local `.env` file!

### 5. Deploy
1. Click **"Create Background Worker"**
2. Render will automatically build and deploy your bot
3. Check the logs to see "Bot is ready!"

## Free Tier Limits
- ✅ 750 hours/month (enough for 24/7 if you only have one service)
- ✅ Automatic deploys from GitHub
- ⚠️ Service spins down after 15 minutes of inactivity (but Discord bots maintain connection, so this won't affect you)

## Monitoring
- View logs in real-time from Render dashboard
- Bot will auto-restart if it crashes
- Automatic deploys when you push to GitHub

## Alternative: Render.com Web Service (if Background Worker doesn't work)
If you can't find "Background Worker", use "Web Service" instead:

**Start Command:**
```bash
python run.py
```

**Add this to your code** (already done in `run.py`):
The bot will run alongside a simple health check endpoint.

---

## Troubleshooting

### Bot shows offline
- Check Render logs for errors
- Verify `DISCORD_TOKEN` is correct
- Make sure intents are enabled in Discord Developer Portal

### Database errors
- Verify `DATABASE_URL` is correct
- Check Supabase connection string format

### Commands not syncing
- Wait up to 1 hour for global commands
- Or set `GUILD_ID` for instant sync (test server only)

---

**After deployment, your setup will be:**
- 🌐 **Dashboard:** Vercel (vercel.app)
- 🤖 **Discord Bot:** Render (render.com)
- 💾 **Database:** Supabase

All three services have free tiers! 🎉
