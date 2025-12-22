# Discord Bot Setup Guide

This guide will walk you through setting up and running your Discord moderation bot.

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Discord Application Setup](#discord-application-setup)
3. [Local Installation](#local-installation)
4. [Configuration](#configuration)
5. [Running the Bot](#running-the-bot)
6. [Deployment](#deployment)

## Prerequisites

Before you begin, ensure you have:
- Python 3.10 or higher installed
- A Discord account
- Basic knowledge of command line/terminal
- (Optional) PostgreSQL for production use

## Discord Application Setup

### Step 1: Create Discord Application

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application"
3. Enter a name for your bot and click "Create"

### Step 2: Create Bot User

1. In your application, go to the "Bot" section
2. Click "Add Bot" and confirm
3. Under "Privileged Gateway Intents", enable:
   - ✅ Presence Intent
   - ✅ Server Members Intent
   - ✅ Message Content Intent
4. Click "Save Changes"
5. Click "Reset Token" and copy your bot token (you'll need this later)
   - ⚠️ **IMPORTANT**: Never share this token publicly!

### Step 3: Configure OAuth2

1. Go to the "OAuth2" section
2. Under "Redirects", add:
   - `http://localhost:8000/callback` (for local development)
   - Your production URL + `/callback` (for production)
3. Click "Save Changes"
4. Copy your Client ID and Client Secret

### Step 4: Invite Bot to Server

1. Go to "OAuth2" → "URL Generator"
2. Select scopes:
   - ✅ `bot`
   - ✅ `applications.commands`
3. Select bot permissions:
   - ✅ Manage Roles
   - ✅ Manage Channels
   - ✅ Kick Members
   - ✅ Ban Members
   - ✅ Moderate Members
   - ✅ Manage Messages
   - ✅ Read Messages/View Channels
   - ✅ Send Messages
   - ✅ Embed Links
   - ✅ Attach Files
   - ✅ Read Message History
4. Copy the generated URL and open it in your browser
5. Select your server and authorize

## Local Installation

### Step 1: Clone or Download

If you have the code in a repository:
```bash
git clone <repository-url>
cd discord-bot
```

### Step 2: Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

## Configuration

### Step 1: Create Environment File

Copy the example environment file:
```bash
copy .env.example .env    # Windows
cp .env.example .env      # Linux/Mac
```

### Step 2: Edit Environment Variables

Open `.env` in a text editor and fill in your values:

```env
# Discord Bot
DISCORD_TOKEN=your_bot_token_here
DISCORD_CLIENT_ID=your_client_id_here
DISCORD_CLIENT_SECRET=your_client_secret_here

# Database (SQLite for local development)
DATABASE_URL=sqlite:///bot.db

# Dashboard
DASHBOARD_SECRET_KEY=your_random_secret_key_here
DASHBOARD_URL=http://localhost:8000
REDIRECT_URI=http://localhost:8000/callback

# Bot Settings
BOT_PREFIX=!
EMBED_COLOR=0x5865F2
```

**How to get values:**
- `DISCORD_TOKEN`: From Step 2 of Discord Application Setup
- `DISCORD_CLIENT_ID`: From OAuth2 section in Discord Developer Portal
- `DISCORD_CLIENT_SECRET`: From OAuth2 section in Discord Developer Portal
- `DASHBOARD_SECRET_KEY`: Generate a random string (e.g., use a password generator)

### Step 3: Generate Secret Key

You can generate a secure secret key using Python:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copy the output and use it as your `DASHBOARD_SECRET_KEY`.

## Running the Bot

### Option 1: Run Bot and Dashboard Separately

**Terminal 1 - Run Bot:**
```bash
python bot/main.py
```

**Terminal 2 - Run Dashboard:**
```bash
python dashboard/main.py
```

### Option 2: Use Docker Compose

```bash
docker-compose up -d
```

To view logs:
```bash
docker-compose logs -f
```

To stop:
```bash
docker-compose down
```

## Initial Setup in Discord

Once the bot is running:

1. Go to your Discord server
2. Run `/setup` to see the setup wizard
3. Configure essential settings:
   ```
   /setlogchannel #mod-logs
   /setwelcomechannel #welcome
   /setwelcomemessage Welcome {user} to {server}!
   /togglewelcome enabled:True
   ```

## Accessing the Dashboard

1. Open your browser and go to `http://localhost:8000`
2. Click "Login with Discord"
3. Authorize the application
4. Select your server to manage settings

## Testing Commands

Try these commands in your Discord server:

**Utility:**
```
/ping
/help
/stats
/userinfo
/serverinfo
```

**Moderation (requires moderator permissions):**
```
/warn @user reason:Breaking rules
/warnings @user
/mute @user duration:10m reason:Spamming
/clear amount:10
```

**Admin (requires administrator permissions):**
```
/settings
/toggleantispam enabled:True
/toggleantilink enabled:True
```

## Troubleshooting

### Bot is not responding
- Check if the bot is online in Discord
- Verify your token is correct in `.env`
- Check the console for error messages
- Ensure intents are enabled in Discord Developer Portal

### Slash commands not showing
- Wait a few minutes for Discord to sync commands
- Try kicking and re-inviting the bot
- Check bot permissions in server settings

### Dashboard login not working
- Verify `REDIRECT_URI` matches exactly in both `.env` and Discord Developer Portal
- Check that `DISCORD_CLIENT_ID` and `DISCORD_CLIENT_SECRET` are correct
- Clear browser cookies and try again

### Database errors
- Ensure the `data` directory exists and is writable
- For PostgreSQL, verify connection string is correct
- Check database logs for specific errors

## Next Steps

- [Deployment Guide](DEPLOYMENT.md) - Deploy to production
- [Commands Reference](COMMANDS.md) - Full command list
- [Dashboard Guide](DASHBOARD.md) - Dashboard features
- [Contributing](CONTRIBUTING.md) - Contribute to the project

## Support

If you need help:
- Check the [FAQ](FAQ.md)
- Open an issue on GitHub
- Join our Discord support server

---

**Important Security Notes:**
- Never commit your `.env` file to version control
- Keep your bot token secret
- Use strong passwords for database
- Enable 2FA on your Discord account
- Regularly update dependencies
