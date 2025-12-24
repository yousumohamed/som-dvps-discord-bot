# 🚀 Quick Start Guide

Get your Discord moderation bot up and running in minutes!

## ⚡ Super Quick Start (Windows)

1. **Download and Extract** the bot files to `C:\code\discord-bot`

2. **Get Discord Bot Token:**
   - Go to https://discord.com/developers/applications
   - Create New Application → Bot → Reset Token → Copy it

3. **Configure:**
   - Copy `.env.example` to `.env`
   - Open `.env` and paste your token

4. **Run:**
   - Double-click `start.bat`
   - Choose option 3 (Both services)

5. **Invite Bot:**
   - Use the invite URL from the console
   - Or generate one at Discord Developer Portal

6. **Access Dashboard:**
   - Open browser to http://localhost:8000
   - Login with Discord

**That's it! Your bot is running! 🎉**

---

## 📋 What You Get

### ✅ Bot Features
- **Moderation**: ban, kick, mute, warn, clear messages
- **Welcome System**: Custom messages with auto-roles
- **Security**: Anti-spam and anti-link protection
- **Logging**: Complete moderation action logs
- **Slash Commands**: Modern Discord commands

### ✅ Dashboard Features
- **OAuth2 Login**: Secure Discord authentication
- **Server Management**: Manage all your servers
- **Settings Control**: Configure bot from web
- **Real-time Updates**: Changes apply instantly

---

## 📁 Project Structure

```
discord-bot/
├── bot/                    # Bot source code
│   ├── main.py            # Bot entry point
│   ├── config.py          # Configuration
│   ├── database.py        # Database models
│   ├── cogs/              # Command modules
│   │   ├── moderation.py  # Moderation commands
│   │   ├── welcome.py     # Welcome system
│   │   ├── admin.py       # Admin commands
│   │   └── utility.py     # Utility commands
│   └── utils/             # Helper functions
│       ├── checks.py      # Permission checks
│       ├── embeds.py      # Embed templates
│       └── helpers.py     # Utility functions
│
├── dashboard/             # Web dashboard
│   ├── main.py           # Dashboard app
│   ├── auth.py           # OAuth2 handler
│   └── templates/        # HTML templates
│       ├── base.html     # Base template
│       ├── index.html    # Home page
│       ├── dashboard.html # Server list
│       └── server.html   # Server settings
│
├── .env.example          # Environment template
├── requirements.txt      # Python dependencies
├── start.bat            # Windows quick start
├── start.sh             # Linux/Mac quick start
├── Dockerfile           # Docker container
├── docker-compose.yml   # Docker services
├── README.md            # Main documentation
├── SETUP.md             # Detailed setup guide
├── DEPLOYMENT.md        # Deployment guide
└── COMMANDS.md          # Commands reference
```

---

## 🎯 First Steps After Installation

### 1. Configure Bot in Discord

```
/setup                              # View setup wizard
/setlogchannel channel:#mod-logs   # Set log channel
/setwelcomechannel channel:#welcome # Set welcome channel
/togglewelcome enabled:True         # Enable welcome
```

### 2. Test Moderation

```
/warn user:@Someone reason:Test warning
/warnings user:@Someone
/mute user:@Someone duration:1m reason:Test
/unmute user:@Someone
```

### 3. Configure Dashboard

1. Go to http://localhost:8000
2. Login with Discord
3. Select your server
4. Configure settings:
   - ✅ Enable welcome messages
   - ✅ Set custom welcome text
   - ✅ Enable anti-spam
   - ✅ Enable anti-link
5. Click "Save Changes"

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [README.md](README.md) | Overview and features |
| [SETUP.md](SETUP.md) | Detailed setup instructions |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Production deployment |
| [COMMANDS.md](COMMANDS.md) | Complete command reference |

---

## 🔧 Common Tasks

### Update Bot Code
```bash
git pull
pip install -r requirements.txt
# Restart bot
```

### View Logs
**Windows:**
```bash
# Logs are in console windows
```

**Linux/Mac:**
```bash
tail -f bot.log
tail -f dashboard.log
```

**Docker:**
```bash
docker-compose logs -f
```

### Backup Database
```bash
# SQLite (default)
copy bot.db bot_backup.db

# PostgreSQL
pg_dump discord_bot > backup.sql
```

---

## 🆘 Troubleshooting

### Bot Not Responding
1. Check if bot is online in Discord
2. Verify token in `.env`
3. Check console for errors
4. Ensure intents are enabled

### Commands Not Showing
1. Wait 5-10 minutes for sync
2. Kick and re-invite bot
3. Check bot permissions

### Dashboard Login Failed
1. Verify `REDIRECT_URI` matches
2. Check Client ID and Secret
3. Clear browser cookies

### Database Errors
1. Check `DATABASE_URL`
2. Ensure database is running
3. Verify permissions

---

## 🌟 Features Showcase

### Moderation Logs
All actions are logged with rich embeds showing:
- Action type with emoji
- User and moderator
- Reason and timestamp
- User avatar

### Welcome Messages
Beautiful embeds with:
- User avatar
- Custom message
- Member count
- Account age
- Auto-role assignment

### Dashboard
Modern web interface with:
- Discord OAuth2 login
- Server selection
- Toggle switches
- Real-time updates
- Mobile responsive

---

## 🚀 Deployment Options

### Railway (Easiest)
```bash
railway login
railway init
railway up
```
**Cost:** Free tier available  
**Time:** 5 minutes

### VPS (Most Control)
```bash
# See DEPLOYMENT.md for full guide
sudo systemctl start discord-bot
sudo systemctl start discord-dashboard
```
**Cost:** $5-10/month  
**Time:** 30 minutes

### Docker (Recommended)
```bash
docker-compose up -d
```
**Cost:** Depends on host  
**Time:** 10 minutes

---

## 💡 Pro Tips

1. **Use the Dashboard**: Easier than commands for configuration
2. **Set Up Logging**: Always know what happened
3. **Test First**: Try commands in a test server
4. **Backup Regularly**: Protect your data
5. **Monitor Logs**: Catch issues early
6. **Update Often**: Get latest features and fixes
7. **Read Docs**: Everything is documented!

---

## 🔐 Security Reminders

- ⚠️ Never share your bot token
- ⚠️ Never commit `.env` to git
- ⚠️ Use strong database passwords
- ⚠️ Enable 2FA on Discord
- ⚠️ Keep dependencies updated
- ⚠️ Use HTTPS in production

---

## 📞 Getting Help

**Documentation:**
- Read the guides in this folder
- Check command reference
- Review troubleshooting section

**Community:**
- Open GitHub issue
- Join Discord support server
- Check existing issues

**Before Asking:**
1. Check logs for errors
2. Review relevant documentation
3. Search existing issues
4. Provide error details

---

## 🎉 You're All Set!

Your Discord moderation bot is ready to use!

**Next Steps:**
1. Invite bot to your server
2. Run `/setup` in Discord
3. Configure settings
4. Test commands
5. Enjoy your bot!

**Need Help?**
- Check [SETUP.md](SETUP.md) for detailed instructions
- See [COMMANDS.md](COMMANDS.md) for command usage
- Read [DEPLOYMENT.md](DEPLOYMENT.md) for production setup

---

**Happy Moderating! 🛡️**
