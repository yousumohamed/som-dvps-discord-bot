# Deployment Guide

This guide covers deploying your Discord bot to production environments.

## Deployment Options

1. [Railway](#railway-deployment) - Easiest, recommended for beginners
2. [VPS (Ubuntu)](#vps-deployment) - More control, recommended for advanced users
3. [Docker](#docker-deployment) - Containerized deployment
4. [Heroku](#heroku-deployment) - Alternative platform

---

## Railway Deployment

Railway is a modern platform that makes deployment simple.

### Prerequisites
- Railway account (free tier available)
- GitHub account (optional but recommended)

### Method 1: Deploy from GitHub

1. **Push your code to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin <your-github-repo-url>
   git push -u origin main
   ```

2. **Connect to Railway:**
   - Go to [railway.app](https://railway.app)
   - Click "Start a New Project"
   - Select "Deploy from GitHub repo"
   - Select your repository
   - Railway will automatically detect your project

3. **Add Environment Variables:**
   - Click on your project
   - Go to "Variables" tab
   - Add all variables from your `.env` file:
     - `DISCORD_TOKEN`
     - `DISCORD_CLIENT_ID`
     - `DISCORD_CLIENT_SECRET`
     - `DATABASE_URL` (Railway can provide PostgreSQL)
     - `DASHBOARD_SECRET_KEY`
     - `DASHBOARD_URL` (your Railway URL)
     - `REDIRECT_URI` (your Railway URL + /callback)

4. **Add PostgreSQL Database (Optional):**
   - Click "New" → "Database" → "PostgreSQL"
   - Railway will automatically set `DATABASE_URL`

5. **Deploy:**
   - Railway will automatically deploy your bot
   - Check logs to ensure it's running

### Method 2: Deploy with Railway CLI

1. **Install Railway CLI:**
   ```bash
   npm i -g @railway/cli
   ```

2. **Login:**
   ```bash
   railway login
   ```

3. **Initialize project:**
   ```bash
   railway init
   ```

4. **Add environment variables:**
   ```bash
   railway variables set DISCORD_TOKEN=your_token
   railway variables set DISCORD_CLIENT_ID=your_client_id
   # ... add all other variables
   ```

5. **Deploy:**
   ```bash
   railway up
   ```

### Running Both Bot and Dashboard on Railway

Create two separate services:

1. **Bot Service:**
   - Start command: `python bot/main.py`

2. **Dashboard Service:**
   - Start command: `python dashboard/main.py`
   - Enable public networking
   - Note the public URL for `DASHBOARD_URL`

---

## VPS Deployment (Ubuntu)

Deploy to your own VPS for full control.

### Prerequisites
- Ubuntu 20.04+ VPS
- SSH access
- Domain name (optional)

### Step 1: Initial Server Setup

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install python3.10 python3-pip python3-venv git nginx -y

# Install PostgreSQL (optional)
sudo apt install postgresql postgresql-contrib -y
```

### Step 2: Create User for Bot

```bash
# Create bot user
sudo adduser discord-bot

# Switch to bot user
sudo su - discord-bot
```

### Step 3: Clone and Setup

```bash
# Clone repository
git clone <your-repo-url>
cd discord-bot

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 4: Configure Environment

```bash
# Create .env file
nano .env

# Add your configuration
# Save with Ctrl+X, Y, Enter
```

### Step 5: Setup PostgreSQL (Optional)

```bash
# Switch to postgres user
sudo -u postgres psql

# Create database and user
CREATE DATABASE discord_bot;
CREATE USER discord WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE discord_bot TO discord;
\q

# Update DATABASE_URL in .env
# DATABASE_URL=postgresql://discord:your_password@localhost/discord_bot
```

### Step 6: Create Systemd Services

**Bot Service:**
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
User=discord-bot
WorkingDirectory=/home/discord-bot/discord-bot
Environment="PATH=/home/discord-bot/discord-bot/venv/bin"
ExecStart=/home/discord-bot/discord-bot/venv/bin/python bot/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Dashboard Service:**
```bash
sudo nano /etc/systemd/system/discord-dashboard.service
```

Add:
```ini
[Unit]
Description=Discord Dashboard
After=network.target

[Service]
Type=simple
User=discord-bot
WorkingDirectory=/home/discord-bot/discord-bot
Environment="PATH=/home/discord-bot/discord-bot/venv/bin"
ExecStart=/home/discord-bot/discord-bot/venv/bin/python dashboard/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### Step 7: Enable and Start Services

```bash
# Reload systemd
sudo systemctl daemon-reload

# Enable services
sudo systemctl enable discord-bot
sudo systemctl enable discord-dashboard

# Start services
sudo systemctl start discord-bot
sudo systemctl start discord-dashboard

# Check status
sudo systemctl status discord-bot
sudo systemctl status discord-dashboard
```

### Step 8: Setup Nginx (for Dashboard)

```bash
sudo nano /etc/nginx/sites-available/discord-dashboard
```

Add:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/discord-dashboard /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 9: Setup SSL with Let's Encrypt

```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx -y

# Get certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal is configured automatically
```

### Useful Commands

```bash
# View logs
sudo journalctl -u discord-bot -f
sudo journalctl -u discord-dashboard -f

# Restart services
sudo systemctl restart discord-bot
sudo systemctl restart discord-dashboard

# Stop services
sudo systemctl stop discord-bot
sudo systemctl stop discord-dashboard

# Update code
cd /home/discord-bot/discord-bot
git pull
source venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart discord-bot
sudo systemctl restart discord-dashboard
```

---

## Docker Deployment

### Prerequisites
- Docker and Docker Compose installed
- `.env` file configured

### Step 1: Build and Run

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

### Step 2: Update

```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose up -d --build
```

### Production Docker Compose

For production, modify `docker-compose.yml`:

```yaml
version: '3.8'

services:
  bot:
    build: .
    restart: always
    env_file: .env
    depends_on:
      - db
    networks:
      - bot-network

  dashboard:
    build: .
    restart: always
    env_file: .env
    ports:
      - "8000:8000"
    depends_on:
      - db
    networks:
      - bot-network
    command: python dashboard/main.py

  db:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_USER: discord
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      POSTGRES_DB: discord_bot
    volumes:
      - postgres-data:/var/lib/postgresql/data
    networks:
      - bot-network

networks:
  bot-network:

volumes:
  postgres-data:
```

---

## Environment Variables for Production

Update these in your production `.env`:

```env
# Use production database
DATABASE_URL=postgresql://user:password@host:5432/dbname

# Use production URLs
DASHBOARD_URL=https://your-domain.com
REDIRECT_URI=https://your-domain.com/callback

# Use secure secret key
DASHBOARD_SECRET_KEY=<long-random-string>

# Set to production
ENVIRONMENT=production
```

---

## Security Checklist

- [ ] Use strong database passwords
- [ ] Enable SSL/HTTPS for dashboard
- [ ] Keep `.env` file secure (never commit)
- [ ] Use environment variables for secrets
- [ ] Enable firewall on VPS
- [ ] Keep system and dependencies updated
- [ ] Use non-root user for bot
- [ ] Enable 2FA on Discord account
- [ ] Regularly backup database
- [ ] Monitor logs for suspicious activity

---

## Monitoring and Maintenance

### Log Monitoring

**Railway:**
- View logs in Railway dashboard

**VPS:**
```bash
# Real-time logs
sudo journalctl -u discord-bot -f

# Last 100 lines
sudo journalctl -u discord-bot -n 100

# Logs from today
sudo journalctl -u discord-bot --since today
```

### Database Backups

**PostgreSQL:**
```bash
# Backup
pg_dump discord_bot > backup_$(date +%Y%m%d).sql

# Restore
psql discord_bot < backup_20240101.sql
```

### Updates

```bash
# Update code
git pull

# Update dependencies
pip install -r requirements.txt --upgrade

# Restart services
sudo systemctl restart discord-bot discord-dashboard
```

---

## Troubleshooting

### Bot not starting
- Check logs: `sudo journalctl -u discord-bot -n 50`
- Verify environment variables
- Check database connection
- Ensure Python version is 3.10+

### Dashboard not accessible
- Check if service is running
- Verify nginx configuration
- Check firewall rules
- Ensure port 8000 is open

### Database connection errors
- Verify DATABASE_URL is correct
- Check PostgreSQL is running
- Verify database credentials
- Check network connectivity

---

## Support

For deployment issues:
- Check logs first
- Review this guide
- Open an issue on GitHub
- Join support Discord server

---

**Remember:** Always test in development before deploying to production!
