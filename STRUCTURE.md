# Project Structure Visualization

```
discord-bot/
│
├── 📁 bot/                          # Discord Bot Core
│   ├── 📄 __init__.py              # Package initializer
│   ├── 🚀 main.py                  # Bot entry point & event handlers
│   ├── ⚙️ config.py                # Configuration & environment variables
│   ├── 💾 database.py              # SQLAlchemy models & database operations
│   │
│   ├── 📁 cogs/                    # Command Modules (Cogs)
│   │   ├── 📄 __init__.py
│   │   ├── 🛡️ moderation.py       # Ban, kick, mute, warn, clear, lock
│   │   ├── 👋 welcome.py           # Welcome messages & auto-roles
│   │   ├── 👑 admin.py             # Server configuration commands
│   │   └── 🔧 utility.py           # Ping, help, stats, info commands
│   │
│   └── 📁 utils/                   # Helper Functions
│       ├── 📄 __init__.py
│       ├── 🔒 checks.py            # Permission decorators & hierarchy
│       ├── 🎨 embeds.py            # Embed templates & formatting
│       └── 🛠️ helpers.py           # Duration parsing, logging, utilities
│
├── 📁 dashboard/                    # Web Dashboard
│   ├── 📄 __init__.py
│   ├── 🌐 main.py                  # FastAPI app & routes
│   ├── 🔐 auth.py                  # Discord OAuth2 handler
│   │
│   ├── 📁 templates/               # HTML Templates (Jinja2)
│   │   ├── 📄 base.html            # Base template with nav & footer
│   │   ├── 🏠 index.html           # Landing page
│   │   ├── 📊 dashboard.html       # Server selection page
│   │   └── ⚙️ server.html          # Server settings page
│   │
│   └── 📁 static/                  # Static Assets
│       ├── 📁 css/                 # Custom CSS (if any)
│       └── 📁 js/                  # Custom JavaScript (if any)
│
├── 📁 data/                         # Data Directory (created at runtime)
│   └── 💾 bot.db                   # SQLite database (if using SQLite)
│
├── 📄 .env.example                 # Environment variables template
├── 🔒 .env                         # Actual environment variables (not in git)
├── 🚫 .gitignore                   # Git ignore rules
│
├── 📦 requirements.txt             # Python dependencies
├── 📋 README.md                    # Main documentation
├── 📖 SETUP.md                     # Setup instructions
├── 🚀 DEPLOYMENT.md                # Deployment guide
├── 📚 COMMANDS.md                  # Command reference
├── ⚡ QUICKSTART.md                # Quick start guide
├── 📊 PROJECT_OVERVIEW.md          # Project architecture
│
├── 🐳 Dockerfile                   # Docker container definition
├── 🐳 docker-compose.yml           # Docker services configuration
├── 🚂 railway.json                 # Railway deployment config
│
├── 🪟 start.bat                    # Windows quick start script
├── 🐧 start.sh                     # Linux/Mac quick start script
│
└── 📜 LICENSE                      # MIT License

```

## 📊 Component Interaction Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                         Discord User                             │
└────────────┬────────────────────────────────────┬───────────────┘
             │                                     │
             │ Slash Commands                      │ Web Browser
             │                                     │
             ▼                                     ▼
┌────────────────────────┐            ┌──────────────────────────┐
│                        │            │                          │
│    Discord Bot         │            │    Web Dashboard         │
│    (bot/main.py)       │            │    (dashboard/main.py)   │
│                        │            │                          │
│  ┌──────────────────┐  │            │  ┌────────────────────┐  │
│  │  Event Handlers  │  │            │  │  OAuth2 Login      │  │
│  │  - on_ready      │  │            │  │  - /login          │  │
│  │  - on_member_join│  │            │  │  - /callback       │  │
│  └──────────────────┘  │            │  └────────────────────┘  │
│                        │            │                          │
│  ┌──────────────────┐  │            │  ┌────────────────────┐  │
│  │  Cogs (Commands) │  │            │  │  Routes            │  │
│  │  - Moderation    │  │            │  │  - /dashboard      │  │
│  │  - Welcome       │  │            │  │  - /server/:id     │  │
│  │  - Admin         │  │            │  │  - /server/:id/... │  │
│  │  - Utility       │  │            │  └────────────────────┘  │
│  └──────────────────┘  │            │                          │
│                        │            │  ┌────────────────────┐  │
│  ┌──────────────────┐  │            │  │  Templates         │  │
│  │  Utils           │  │            │  │  - Jinja2 Render   │  │
│  │  - Checks        │  │            │  │  - HTML Response   │  │
│  │  - Embeds        │  │            │  └────────────────────┘  │
│  │  - Helpers       │  │            │                          │
│  └──────────────────┘  │            └──────────┬───────────────┘
│                        │                       │
└────────────┬───────────┘                       │
             │                                   │
             │                                   │
             ▼                                   ▼
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│                    Database (SQLAlchemy)                         │
│                    - guild_settings                              │
│                    - warnings                                    │
│                    - moderation_logs                             │
│                    - command_settings                            │
│                                                                  │
│  Storage: SQLite (dev) / PostgreSQL (prod)                       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## 🔄 Request Flow Examples

### Moderation Command Flow

```
User types: /ban @Spammer reason:Spam
    │
    ▼
Discord sends interaction to Bot
    │
    ▼
Bot receives interaction (main.py)
    │
    ▼
Routes to Moderation Cog (moderation.py)
    │
    ▼
Permission Check (checks.py)
    │
    ├─ ✅ Has permission → Continue
    │
    ▼
Hierarchy Check (checks.py)
    │
    ├─ ✅ Can ban target → Continue
    │
    ▼
Execute Ban (Discord API)
    │
    ▼
Log to Database (database.py)
    │
    ▼
Send Log Embed (embeds.py → helpers.py)
    │
    ▼
Respond to User (interaction.response)
```

### Dashboard Settings Update Flow

```
User clicks "Save Changes" on dashboard
    │
    ▼
Browser sends POST to /server/:id/update
    │
    ▼
Dashboard receives request (main.py)
    │
    ▼
Verify session token (auth.py)
    │
    ├─ ✅ Valid session → Continue
    │
    ▼
Verify user has access to server (OAuth2 API)
    │
    ├─ ✅ User is admin → Continue
    │
    ▼
Update database (database.py)
    │
    ▼
Redirect to server page with success message
    │
    ▼
Bot automatically uses new settings
```

### Welcome Message Flow

```
New user joins Discord server
    │
    ▼
Discord sends member_join event to Bot
    │
    ▼
Welcome Cog receives event (welcome.py)
    │
    ▼
Get guild settings from database (database.py)
    │
    ├─ Welcome enabled? → ✅ Yes
    │
    ▼
Get welcome channel
    │
    ▼
Create welcome embed (embeds.py)
    │
    ▼
Send to welcome channel
    │
    ▼
Auto-role assignment (if configured)
```

## 🗄️ Database Relationships

```
┌─────────────────────┐
│  guild_settings     │
│  ─────────────────  │
│  guild_id (PK)      │◄────┐
│  prefix             │     │
│  log_channel_id     │     │
│  welcome_channel_id │     │
│  welcome_message    │     │
│  welcome_enabled    │     │
│  auto_role_id       │     │
│  anti_spam_enabled  │     │
│  anti_link_enabled  │     │
└─────────────────────┘     │
                            │
                            │ References
                            │
┌─────────────────────┐     │
│  warnings           │     │
│  ─────────────────  │     │
│  id (PK)            │     │
│  guild_id (FK)      │─────┤
│  user_id            │     │
│  moderator_id       │     │
│  reason             │     │
│  created_at         │     │
└─────────────────────┘     │
                            │
┌─────────────────────┐     │
│  moderation_logs    │     │
│  ─────────────────  │     │
│  id (PK)            │     │
│  guild_id (FK)      │─────┤
│  user_id            │     │
│  moderator_id       │     │
│  action_type        │     │
│  reason             │     │
│  duration           │     │
│  created_at         │     │
└─────────────────────┘     │
                            │
┌─────────────────────┐     │
│  command_settings   │     │
│  ─────────────────  │     │
│  id (PK)            │     │
│  guild_id (FK)      │─────┘
│  command_name       │
│  enabled            │
│  created_at         │
└─────────────────────┘
```

## 🔐 Authentication Flow

```
┌──────────────┐
│   User       │
└──────┬───────┘
       │
       │ 1. Clicks "Login with Discord"
       ▼
┌──────────────────┐
│   Dashboard      │
│   /login         │
└──────┬───────────┘
       │
       │ 2. Redirects to Discord OAuth
       ▼
┌──────────────────┐
│   Discord        │
│   OAuth2         │
└──────┬───────────┘
       │
       │ 3. User authorizes
       ▼
┌──────────────────┐
│   Dashboard      │
│   /callback      │
└──────┬───────────┘
       │
       │ 4. Exchange code for token
       ▼
┌──────────────────┐
│   Discord API    │
│   /oauth2/token  │
└──────┬───────────┘
       │
       │ 5. Returns access token
       ▼
┌──────────────────┐
│   Dashboard      │
│   Creates session│
└──────┬───────────┘
       │
       │ 6. Sets session cookie
       ▼
┌──────────────────┐
│   User           │
│   Authenticated  │
└──────────────────┘
```

---

This visualization helps understand:
- 📁 File organization
- 🔄 Data flow
- 🗄️ Database structure
- 🔐 Authentication process
- 🎯 Component interactions
