# Som DVPS Discord Bot 🤖

A professional, production-ready Discord moderation bot with a modern web dashboard built using Python, discord.py, FastAPI, and deployed on Vercel with Supabase.

![Website Preview](https://raw.githubusercontent.com/yousumohamed/Python-discord-bot/main/public/readme%20images/website.png)

## Features ✨

### Moderation System 🛡️
- `/ban` - Ban users from the server
- `/kick` - Kick users from the server
- `/mute` - Timeout users (temporary mute)
- `/unmute` - Remove timeout from users
- `/warn` - Warn users for rule violations
- `/warnings` - View user warning history
- `/clear` - Bulk delete messages
- `/lock` / `/unlock` - Lock/unlock channels
- Anti-spam protection
- Anti-link protection
- Role-based permission system
- Comprehensive moderation logging

### Welcome System 👋
- Automatic welcome messages with rich embeds
- Customizable welcome text with placeholders
- Custom images and thumbnails
- Auto-role assignment for members and bots
- Server-specific configuration
- Dashboard management

### Reaction Roles & Button Roles 🎭
- Self-assignable roles via reactions
- Button-based role assignment
- Custom emoji support
- Multiple role panels per server

### Announcements 📢
- Beautiful embed announcements
- Custom colors and images
- @everyone and @here mentions
- Dashboard-based creation

### Webhooks 🔗
- Custom webhook management
- Send messages via webhooks
- Full embed support

### Web Dashboard 🌐
![Dashboard Preview](https://raw.githubusercontent.com/yousumohamed/Python-discord-bot/main/public/readme%20images/Dashboard.png)

- Discord OAuth2 authentication
- Server management interface
- Enable/disable commands per server
- Configure welcome messages
- Manage moderation settings
- View server statistics
- Modern, responsive UI with dark mode
- Real-time configuration updates

![Admin Dashboard](https://raw.githubusercontent.com/yousumohamed/Python-discord-bot/main/public/readme%20images/Admin%20Dashboard.png)

### Documentation 📚
![Documentation](https://raw.githubusercontent.com/yousumohamed/Python-discord-bot/main/public/readme%20images/bot%20docs.png)

- Comprehensive built-in documentation
- Interactive guides for all features
- Setup tutorials
- Command reference

### Additional Features
- Slash commands (Application Commands)
- Modular cog system
- Database persistence (Supabase PostgreSQL)
- Comprehensive logging
- Error handling and reconnection
- 24/7 hosting ready
- Vercel serverless deployment

## Tech Stack 🛠️

- **Python 3.12+**
- **discord.py** - Discord API wrapper
- **FastAPI** - Web dashboard backend
- **SQLAlchemy** - Database ORM
- **Supabase (PostgreSQL)** - Cloud database
- **Vercel** - Serverless hosting
- **Jinja2** - Template engine
- **TailwindCSS** - Modern styling

## Project Structure 📁

```
discord-bot/
├── bot/
│   ├── __init__.py
│   ├── main.py                 # Bot entry point
│   ├── config.py               # Configuration management
│   ├── database.py             # Database models and setup
│   ├── cogs/
│   │   ├── __init__.py
│   │   ├── moderation.py       # Moderation commands
│   │   ├── welcome.py          # Welcome system
│   │   ├── admin.py            # Admin commands
│   │   ├── utility.py          # Utility commands
│   │   ├── automod.py          # Auto-moderation
│   │   ├── webhooks.py         # Webhook management
│   │   ├── reaction_roles.py   # Reaction roles
│   │   ├── announcements.py    # Announcements
│   │   └── custom.py           # Custom commands
│   └── utils/
│       ├── __init__.py
│       ├── checks.py           # Permission checks
│       ├── embeds.py           # Embed templates
│       └── helpers.py          # Helper functions
├── dashboard/
│   ├── __init__.py
│   ├── main.py                 # Dashboard entry point
│   ├── auth.py                 # OAuth2 authentication
│   ├── static/
│   │   ├── app_icon.jpeg
│   │   ├── screenshot.png
│   │   └── default_icons/
│   └── templates/
│       ├── index.html
│       ├── dashboard.html
│       ├── server.html
│       ├── docs_*.html
│       └── ...
├── public/                     # Static assets for Vercel
│   ├── static/
│   └── readme images/
├── .env.example
├── .gitignore
├── requirements.txt
├── vercel.json                 # Vercel configuration
├── migrate.py                  # Database migration script
└── README.md
```

## Installation 🚀

### Prerequisites
- Python 3.12 or higher
- Supabase account (free tier available)
- Discord Bot Token
- Discord OAuth2 Application
- Vercel account (for dashboard hosting)

### Step 1: Clone the Repository
```bash
git clone <repository-url>
cd discord-bot
```

### Step 2: Create Virtual Environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Set Up Supabase Database

1. Go to [Supabase](https://supabase.com) and create a new project
2. Wait for the database to initialize
3. Go to **Project Settings** → **Database**
4. Copy the **Connection String** (Session Pooler recommended for IPv4 compatibility)
5. The URL format should be:
   ```
   postgresql://postgres.<project-ref>:<password>@aws-1-eu-west-1.pooler.supabase.com:5432/postgres
   ```

### Step 5: Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```env
# Discord Bot
DISCORD_TOKEN=your_bot_token_here
DISCORD_CLIENT_ID=your_client_id
DISCORD_CLIENT_SECRET=your_client_secret

# Database (Supabase)
DATABASE_URL=postgresql://postgres.<project-ref>:<password>@aws-1-eu-west-1.pooler.supabase.com:5432/postgres

# Dashboard
DASHBOARD_SECRET_KEY=your_secret_key_here
DASHBOARD_URL=https://your-project.vercel.app
REDIRECT_URI=https://your-project.vercel.app/callback

# Bot Settings
BOT_PREFIX=!
EMBED_COLOR=0x5865F2
GUILD_ID=your_test_guild_id  # Optional: for faster command sync during development
OWNER_ID=your_discord_user_id
```

### Step 6: Set Up Discord Application

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to **Bot** section and create a bot
4. Copy the token to `.env`
5. Enable these **Privileged Gateway Intents**:
   - Server Members Intent
   - Message Content Intent
6. Go to **OAuth2** section
7. Add redirect URLs:
   - `http://localhost:8000/callback` (for local development)
   - `https://your-project.vercel.app/callback` (for production)
8. Copy Client ID and Client Secret to `.env`

### Step 7: Initialize Database

Run the migration script to create all necessary tables:

```bash
python migrate.py
```

You should see: `INFO:__main__:Migration complete.`

### Step 8: Run the Bot Locally

```bash
# Run both bot and dashboard together
python run.py
```

The bot will start and the dashboard will be available at `http://localhost:8000`

### Step 9: Invite Bot to Server

Generate invite URL with these scopes:
- `bot`
- `applications.commands`

And these permissions:
- Manage Roles
- Manage Channels
- Kick Members
- Ban Members
- Moderate Members
- Manage Messages
- Read Messages/View Channels
- Send Messages
- Embed Links
- Attach Files
- Read Message History
- Manage Webhooks

URL format:
```
https://discord.com/api/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=1099511627782&scope=bot%20applications.commands
```

## Deployment 🌐

### Dashboard Deployment (Vercel)

1. **Push to GitHub:**
   ```bash
   git add .
   git commit -m "Initial commit"
   git push origin main
   ```

2. **Deploy to Vercel:**
   - Go to [Vercel](https://vercel.com)
   - Click **"Add New..."** → **"Project"**
   - Import your GitHub repository
   - **Configure Environment Variables** (add all from your `.env` file):
     - `DISCORD_TOKEN`
     - `DISCORD_CLIENT_ID`
     - `DISCORD_CLIENT_SECRET`
     - `DATABASE_URL`
     - `DASHBOARD_SECRET_KEY`
     - `DASHBOARD_URL` (use your Vercel URL: `https://your-project.vercel.app`)
     - `REDIRECT_URI` (use: `https://your-project.vercel.app/callback`)
     - `OWNER_ID`
     - `GUILD_ID` (optional)
   - Click **Deploy**

3. **Update Discord OAuth2:**
   - Go back to Discord Developer Portal
   - Add your Vercel URL to OAuth2 redirects: `https://your-project.vercel.app/callback`

4. **Redeploy Vercel** (to apply environment variable changes):
   - Go to **Deployments** tab
   - Click the three dots on the latest deployment
   - Click **Redeploy**

### Bot Hosting (Run Locally or VPS)

The bot needs to run 24/7 to stay online. Options:

**Option 1: Run Locally**
```bash
python run.py
```
Keep this terminal open. The bot will stay online as long as your computer is on.

**Option 2: VPS Deployment (Ubuntu)**

1. Set up a VPS (DigitalOcean, Linode, etc.)
2. Install Python:
   ```bash
   sudo apt update && sudo apt upgrade -y
   sudo apt install python3.12 python3-pip python3-venv -y
   ```

3. Clone and setup:
   ```bash
   git clone <repository-url>
   cd discord-bot
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

4. Configure `.env` file:
   ```bash
   nano .env
   # Paste your configuration
   ```

5. Create systemd service:
   ```bash
   sudo nano /etc/systemd/system/discord-bot.service
   ```

   Add:
   ```ini
   [Unit]
   Description=Som DVPS Discord Bot
   After=network.target

   [Service]
   Type=simple
   User=your_user
   WorkingDirectory=/path/to/discord-bot
   Environment="PATH=/path/to/discord-bot/venv/bin"
   ExecStart=/path/to/discord-bot/venv/bin/python run.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

6. Enable and start:
   ```bash
   sudo systemctl enable discord-bot
   sudo systemctl start discord-bot
   sudo systemctl status discord-bot
   ```

## Usage 📖

### Bot Commands

**Moderation:**
- `/ban @user [reason]` - Ban a user
- `/kick @user [reason]` - Kick a user
- `/mute @user <duration> [reason]` - Mute a user
- `/unmute @user` - Unmute a user
- `/warn @user <reason>` - Warn a user
- `/warnings @user` - View user warnings
- `/clear <amount>` - Delete messages
- `/lock [channel]` - Lock a channel
- `/unlock [channel]` - Unlock a channel

**Utility:**
- `/ping` - Check bot latency
- `/help` - Show help menu
- `/stats` - Server statistics
- `/userinfo @user` - User information

**Admin:**
- `/setup` - Initial server setup
- `/setlogchannel #channel` - Set moderation log channel
- `/setwelcomechannel #channel` - Set welcome channel

**Reaction Roles:**
- `/reactionrole create` - Create reaction role panel
- `/reactionrole add` - Add role to existing panel
- `/reactionrole remove` - Remove role from panel

**Announcements:**
- Use the web dashboard for easy announcement creation

**Webhooks:**
- `/webhook create <name> #channel` - Create webhook
- `/webhook send <name> <message>` - Send via webhook
- `/webhook list` - List all webhooks

### Dashboard

1. Navigate to your Vercel URL (e.g., `https://som-dvps.vercel.app`)
2. Click **"Login"**
3. Authorize the application
4. Select a server to manage
5. Configure settings:
   - Enable/disable commands
   - Set welcome messages and images
   - Configure auto-roles
   - Manage moderation settings
   - Send announcements
   - Create webhooks

## Database Schema 📊

### Tables

**guild_settings**
- guild_id (Primary Key)
- prefix
- log_channel_id
- welcome_channel_id
- welcome_message
- welcome_image_url
- welcome_thumbnail_url
- welcome_embed_color
- auto_role_id
- auto_bot_role_id
- anti_spam_enabled
- anti_link_enabled
- embed_color

**warnings**
- id (Primary Key)
- guild_id
- user_id
- moderator_id
- reason
- created_at

**moderation_logs**
- id (Primary Key)
- guild_id
- user_id
- moderator_id
- action_type
- reason
- duration
- created_at

**reaction_roles**
- id (Primary Key)
- guild_id
- message_id
- channel_id
- emoji
- role_id

**button_roles**
- id (Primary Key)
- guild_id
- channel_id
- message_id
- role_id
- label
- emoji
- style

**webhooks**
- id (Primary Key)
- guild_id
- name
- webhook_url
- created_at

**announcements**
- id (Primary Key)
- guild_id
- channel_id
- title
- description
- color
- image_url
- thumbnail_url
- footer_text
- sent_by
- created_at

**custom_commands**
- id (Primary Key)
- guild_id
- name
- response
- image_url
- send_as_embed

## Security 🔒

- Never commit `.env` file
- Use environment variables for all secrets
- Validate all user inputs
- Use parameterized database queries
- Implement proper permission checks
- Secure OAuth2 flow with HTTPS
- Supabase provides SSL encryption by default

## Troubleshooting 🔧

### Bot won't start
- Check that `DISCORD_TOKEN` is correct
- Verify all intents are enabled in Discord Developer Portal
- Check database connection string

### Dashboard shows 500 error
- Check Vercel logs for detailed error messages
- Verify all environment variables are set correctly
- Ensure `DATABASE_URL` uses the Session Pooler endpoint

### Commands not showing
- Wait a few minutes for Discord to sync commands
- Try kicking and re-inviting the bot
- Check that bot has `applications.commands` scope

### Database connection fails
- Verify Supabase project is active
- Check that you're using the Session Pooler URL (port 5432)
- Ensure password is correct and URL-encoded if it contains special characters

## Contributing 🤝

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## Support 💬

For issues and questions:
- Open an issue on GitHub
- Join our [Discord server](https://discord.gg/6ERE4XFwW9)

## License 📄

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments 🙏

- discord.py community
- FastAPI team
- Supabase team
- Vercel team
- All contributors

---

Made with ❤️ by Som DVPS Team

**Live Demo:** [https://som-dvps.vercel.app](https://som-dvps.vercel.app)
