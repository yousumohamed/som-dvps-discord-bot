# Discord Moderation Bot 🤖

A professional, production-ready Discord moderation bot with a web dashboard built using Python and discord.py.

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
- Customizable welcome text
- Auto-role assignment
- Server-specific configuration
- Dashboard management

### Web Dashboard 🌐
- Discord OAuth2 authentication
- Server management interface
- Enable/disable commands per server
- Configure welcome messages
- Manage moderation settings
- View server statistics
- Modern, responsive UI

### Additional Features
- Slash commands (Application Commands)
- Modular cog system
- Database persistence (SQLite/PostgreSQL)
- Comprehensive logging
- Error handling and reconnection
- 24/7 hosting ready
- Docker support

## Tech Stack 🛠️

- **Python 3.10+**
- **discord.py** - Discord API wrapper
- **FastAPI** - Web dashboard backend
- **SQLAlchemy** - Database ORM
- **PostgreSQL/SQLite** - Database
- **Jinja2** - Template engine
- **TailwindCSS** - Styling
- **Docker** - Containerization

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
│   │   └── utility.py          # Utility commands
│   └── utils/
│       ├── __init__.py
│       ├── checks.py           # Permission checks
│       ├── embeds.py           # Embed templates
│       └── helpers.py          # Helper functions
├── dashboard/
│   ├── __init__.py
│   ├── main.py                 # Dashboard entry point
│   ├── auth.py                 # OAuth2 authentication
│   ├── routes.py               # Web routes
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   └── templates/
│       ├── base.html
│       ├── index.html
│       ├── login.html
│       ├── dashboard.html
│       ├── server.html
│       └── settings.html
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── railway.json
└── README.md
```

## Installation 🚀

### Prerequisites
- Python 3.10 or higher
- PostgreSQL (optional, SQLite works too)
- Discord Bot Token
- Discord OAuth2 Application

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

### Step 4: Configure Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:

```env
# Discord Bot
DISCORD_TOKEN=your_bot_token_here
DISCORD_CLIENT_ID=your_client_id
DISCORD_CLIENT_SECRET=your_client_secret

# Database
DATABASE_URL=sqlite:///bot.db
# For PostgreSQL: postgresql://user:password@localhost/dbname

# Dashboard
DASHBOARD_SECRET_KEY=your_secret_key_here
DASHBOARD_URL=http://localhost:8000
REDIRECT_URI=http://localhost:8000/callback

# Bot Settings
BOT_PREFIX=!
EMBED_COLOR=0x5865F2
```

### Step 5: Set Up Discord Application

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to "Bot" section and create a bot
4. Copy the token to `.env`
5. Enable these Privileged Gateway Intents:
   - Server Members Intent
   - Message Content Intent
6. Go to "OAuth2" section
7. Add redirect URL: `http://localhost:8000/callback`
8. Copy Client ID and Client Secret to `.env`

### Step 6: Invite Bot to Server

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

URL format:
```
https://discord.com/api/oauth2/authorize?client_id=YOUR_CLIENT_ID&permissions=1099511627782&scope=bot%20applications.commands
```

### Step 7: Run the Bot

```bash
# Run bot only
python bot/main.py

# Run dashboard only
python dashboard/main.py

# Run both (use separate terminals)
python bot/main.py
python dashboard/main.py
```

## Hosting 🌐

### Railway Deployment

1. Install Railway CLI:
```bash
npm i -g @railway/cli
```

2. Login to Railway:
```bash
railway login
```

3. Initialize project:
```bash
railway init
```

4. Add environment variables in Railway dashboard

5. Deploy:
```bash
railway up
```

### VPS Deployment (Ubuntu)

1. Update system:
```bash
sudo apt update && sudo apt upgrade -y
```

2. Install Python and dependencies:
```bash
sudo apt install python3.10 python3-pip python3-venv postgresql -y
```

3. Clone repository:
```bash
git clone <repository-url>
cd discord-bot
```

4. Set up virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

5. Configure environment variables:
```bash
nano .env
# Add your configuration
```

6. Set up systemd service:
```bash
sudo nano /etc/systemd/system/discord-bot.service
```

Add:
```ini
[Unit]
Description=Discord Bot
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/discord-bot
Environment="PATH=/path/to/discord-bot/venv/bin"
ExecStart=/path/to/discord-bot/venv/bin/python bot/main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

7. Create dashboard service:
```bash
sudo nano /etc/systemd/system/discord-dashboard.service
```

Add similar configuration with `dashboard/main.py`

8. Enable and start services:
```bash
sudo systemctl enable discord-bot
sudo systemctl enable discord-dashboard
sudo systemctl start discord-bot
sudo systemctl start discord-dashboard
```

9. Check status:
```bash
sudo systemctl status discord-bot
sudo systemctl status discord-dashboard
```

### Docker Deployment

1. Build and run with Docker Compose:
```bash
docker-compose up -d
```

2. View logs:
```bash
docker-compose logs -f
```

3. Stop services:
```bash
docker-compose down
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

**Admin:**
- `/setup` - Initial server setup
- `/setlogchannel #channel` - Set moderation log channel
- `/setwelcomechannel #channel` - Set welcome channel

### Dashboard

1. Navigate to `http://localhost:8000`
2. Click "Login with Discord"
3. Authorize the application
4. Select a server to manage
5. Configure settings:
   - Enable/disable commands
   - Set welcome messages
   - Configure auto-roles
   - Manage moderation settings

## Database Schema 📊

### Tables

**guild_settings**
- guild_id (Primary Key)
- prefix
- log_channel_id
- welcome_channel_id
- welcome_message
- auto_role_id
- anti_spam_enabled
- anti_link_enabled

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
- created_at

## Security 🔒

- Never commit `.env` file
- Use environment variables for all secrets
- Implement rate limiting on dashboard
- Validate all user inputs
- Use parameterized database queries
- Implement proper permission checks
- Secure OAuth2 flow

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
- Join our Discord server

## License 📄

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments 🙏

- discord.py community
- FastAPI team
- All contributors

---

Made with ❤️ by [Your Name]
