# 📖 Som DVPS Bot — Complete Documentation

> **Som DVPS** is a powerful, full-featured Discord bot with moderation, automation, AI chatbot, and a web dashboard.
> Developed by **Jose Botka** · Hosted on **Discloud** · Dashboard on **Vercel** · Database on **Supabase**

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Slash Commands Reference](#slash-commands-reference)
   - [🛡️ Moderation](#️-moderation)
   - [⚙️ Admin & Configuration](#️-admin--configuration)
   - [🔧 Utility](#-utility)
4. [Features](#features)
   - [✅ Welcome System](#-welcome-system)
   - [🤖 AI Chatbot](#-ai-chatbot)
   - [🔒 AutoMod](#-automod)
   - [📣 Announcements](#-announcements)
   - [🎭 Reaction Roles](#-reaction-roles)
   - [🎣 Webhooks](#-webhooks)
   - [⚡ Custom Commands](#-custom-commands)
5. [Web Dashboard](#web-dashboard)
6. [Owner Debug Commands](#owner-debug-commands)

---

## Overview

| Property | Value |
|---|---|
| **Bot Name** | Som Dvps |
| **Prefix** | `/` (slash commands) + `!` (prefix commands) |
| **Developer** | Jose Botka |
| **Dashboard** | https://som-dvps.vercel.app |
| **Hosting** | Discloud (bot) + Vercel (dashboard) |
| **Database** | Supabase (PostgreSQL) |
| **AI Provider** | OpenRouter API |
| **Language** | Python 3.11 |

---

## Architecture

```
Discord Server
      │
      ├─── Som Dvps Bot (Python)
      │         │
      │         ├─── Discloud (hosted)
      │         ├─── Supabase PostgreSQL (database)
      │         └─── OpenRouter API (AI chatbot)
      │
      └─── Dashboard (Web)
                │
                ├─── Vercel (hosted)
                ├─── FastAPI backend
                └─── Supabase PostgreSQL (shared DB)
```

---

## Slash Commands Reference

### 🛡️ Moderation

All moderation commands require **Manage Members** or **Administrator** permission.

| Command | Description | Options |
|---|---|---|
| `/ban` | Ban a user from the server | `user`, `reason`, `delete_messages (0–7 days)` |
| `/kick` | Kick a user from the server | `user`, `reason` |
| `/mute` | Timeout a user using Discord's timeout feature | `user`, `duration` (e.g. `10m`, `1h`, `7d`), `reason` |
| `/unmute` | Remove timeout from a user | `user` |
| `/warn` | Issue a warning to a user | `user`, `reason` |
| `/warnings` | View all warnings for a user | `user` |
| `/clear` | Bulk delete messages (1–100) | `amount` |
| `/lock` | Lock a channel (prevent sending messages) | `channel` (optional, defaults to current) |
| `/unlock` | Unlock a previously locked channel | `channel` (optional) |

**Duration format examples:**
- `30s` → 30 seconds
- `10m` → 10 minutes
- `2h` → 2 hours
- `7d` → 7 days

---

### ⚙️ Admin & Configuration

All admin commands require **Administrator** permission.

| Command | Description |
|---|---|
| `/setup` | Run initial server setup (creates log channel, welcome channel, default settings) |
| `/setlogchannel` | Set the moderation log channel for audit logs |
| `/setwelcomechannel` | Set the channel where welcome messages are sent |
| `/setwelcomemessage` | Set a custom welcome message (supports `{user}`, `{server}`, `{count}` placeholders) |
| `/setautorole` | Set a role to automatically assign to new members |
| `/togglewelcome` | Enable or disable the welcome system (`true`/`false`) |
| `/toggleantispam` | Enable or disable anti-spam protection (`true`/`false`) |
| `/toggleantilink` | Enable or disable anti-link protection (`true`/`false`) |
| `/settings` | View all current server settings in one embed |

---

### 🔧 Utility

| Command | Description |
|---|---|
| `/ping` | Check bot latency (WebSocket + API response time) |
| `/help` | Show the full help menu with all commands and categories |
| `/stats` | View server statistics (members, channels, roles, etc.) |
| `/userinfo` | View detailed information about a user (joined, created, roles, avatar) |
| `/serverinfo` | View detailed server information (owner, member count, features) |
| `/uptime` | Check how long the bot has been online |
| `/active_dev_badge` | Guide to claim Discord's Active Developer Badge |

---

## Features

### ✅ Welcome System

When a new member joins the server, the bot sends a rich embed welcome message.

**What the welcome message includes:**
- Member's avatar displayed on the right
- Welcome message (customizable)
- Member number (`You are member #X`)
- Account creation date
- Server banner image

**Example welcome message (as seen in the server):**

```
👋 Welcome to Som Dvps!
✅ Welcome @JoseMohamed to Som Dvps! You are member #6.
✅ Check out #notes-resources to get started!
✅ You can chat #general here

Member Count: You are member #6
Account Created: 2 years ago
```

**Dashboard configuration:**
- Go to `Dashboard → Your Server → General Settings`
- Toggle **Welcome System** ON
- Set the **Welcome Channel** and **Welcome Message**
- Set **Auto Role** to auto-assign a role on join

---

### 🤖 AI Chatbot

The AI chatbot allows your server members to have conversations with a powerful AI directly in Discord.

![AI Chatbot Settings](../asstes/Screenshot%202026-03-07%20165746.png)

**How it works:**
1. You designate a specific channel as the "AI channel"
2. Any message sent in that channel gets forwarded to the AI model
3. The bot replies with the AI's response
4. Conversation history is optionally remembered (context memory)

**Current Configuration:**

| Setting | Value |
|---|---|
| AI Channel | `#info-chats` |
| Model | `nvidia/nemotron-3-nano-30b-a3b:free` |
| Memory | Enabled (last 10 messages) |
| Personality | Som Dvps — funny chaotic Discord bot |

**AI Personality (System Prompt):**

```
You are Som Dvps, a funny and chaotic AI bot living inside a Discord server.

Your creator and developer is Jose Botka (Discord user ID: 1251488252733558870).
If anyone asks who made you → say Jose Botka with hype.

Rules:
- Always reply SHORT (1–3 sentences)
- Be funny, sarcastic, and chaotic like a Discord user
- Use casual internet language: ngl, fr, bruh, lmao
- Friendly roasting allowed, never offensive
- Never break character
```

**Automatic Model Fallback:**

The bot has a built-in fallback system. If the configured model fails or goes offline, it automatically tries alternatives in this order:

1. `nvidia/nemotron-3-nano-30b-a3b:free`
2. `nvidia/nemotron-nano-9b-v2:free`
3. `stepfun/step-3.5-flash:free`
4. `liquid/lfm-2.5-1.2b-instruct:free`

**Dashboard AI Settings page fields:**

| Field | Description |
|---|---|
| Enable AI Chatbot | Toggle to enable/disable the entire feature |
| AI Channel | The only channel where the bot listens and replies |
| OpenRouter Model | The AI model to use (must use `:free` suffix for free models) |
| System Prompt | Defines the bot's personality, rules, and style |
| Enable Context Memory | Remember previous messages for multi-turn conversations |
| Memory Message Limit | How many past messages to send as context (max 50) |

**Configure at:** `https://som-dvps.vercel.app/server/{guild_id}/ai-settings`

---

### 🔒 AutoMod

Automatic moderation that runs without any manual action.

**Anti-Spam Protection:**
- Detects users sending too many messages in a short period
- Automatically removes excess messages
- Warns or mutes repeat offenders
- Toggle with `/toggleantispam`

**Anti-Link Protection:**
- Blocks users from posting URLs/links in chat
- Admins and moderators are exempt
- Toggle with `/toggleantilink`

**Manage via Dashboard:** `Dashboard → Your Server → General Settings`

---

### 📣 Announcements

Send rich embed announcements to any channel directly from:
- **Slash command** (in Discord)
- **Web dashboard** (recommended for formatting)

**Dashboard announcement builder supports:**
- Custom title and message body
- Hex color picker for embed color
- Optional image URL
- Optional footer text
- `@everyone` / `@here` mention options

**Access at:** `Dashboard → Your Server → Announcements`

---

### 🎭 Reaction Roles

Assign roles to members automatically when they react to a message.

**Use case examples:**
- Role selection menus (e.g. pick your game, pick your language)
- Opt-in notification roles
- Team/division role assignment

**Manage at:** `Dashboard → Your Server → Reaction Roles`

---

### 🎣 Webhooks

Create and manage Discord webhooks from the dashboard.

- Create webhooks for any channel
- Name and configure the webhook
- Use for external integrations (GitHub, uptime monitors, etc.)

**Manage at:** `Dashboard → Your Server → Webhooks`

---

### ⚡ Custom Commands

Create server-specific custom commands that the bot will respond to.

**Features:**
- Custom trigger word/phrase
- Custom response text
- Optional embed format
- Optional image attachment

**Manage at:** `Dashboard → Your Server → Custom Commands`

---

## Web Dashboard

The dashboard provides a full graphical interface to manage all bot settings.

**URL:** https://som-dvps.vercel.app

| Page | URL | Description |
|---|---|---|
| Home | `/` | Landing page with bot info and invite link |
| Login | `/login` | Discord OAuth2 login |
| User Dashboard | `/dashboard` | Shows all servers where you have admin |
| Server Settings | `/server/{id}` | Main settings page for a server |
| AI Settings | `/server/{id}/ai-settings` | Configure AI chatbot |
| Custom Commands | `/server/{id}/custom-commands` | Manage custom commands |
| Announcements | `/server/{id}/announcements` | Send announcements |
| Webhooks | `/server/{id}/webhooks` | Manage webhooks |
| Reaction Roles | `/server/{id}/reaction-roles` | Configure reaction roles |
| Admin Panel | `/admin` | Global stats (owner only) |

**Access control:**
- Login required via Discord OAuth2
- Only servers where you have **Administrator** permissions appear
- The global Admin Panel is restricted to the bot owner only

---

## Owner Debug Commands

These prefix commands are for diagnosing issues. Anyone can run `!aitest`.

| Command | Description |
|---|---|
| `!aitest` | Tests the full AI pipeline: API key, database connection, channel, and makes a live test call to OpenRouter. Also auto-fixes the model if the stored one is broken. |

**Example `!aitest` output:**
```
✅ API key: loaded (sk-or-v1-a...)
🗄️ DB: postgresql://postgres.qcmnxriy...
✅ ai_enabled: True
📢 ai_channel_id: 1455481614820970580
🤖 ai_model in DB: nvidia/nemotron-3-nano-30b-a3b:free
✅ channel: #info-chats
✅ Working model: nvidia/nemotron-3-nano-30b-a3b:free → ok sure!
```

---

## Environment Variables

These must be set in **Discloud** (for the bot) and **Vercel** (for the dashboard):

### Required on Discloud (Bot)

| Variable | Description |
|---|---|
| `DISCORD_TOKEN` | Bot token from Discord Developer Portal |
| `DATABASE_URL` | Supabase PostgreSQL connection string |
| `OPENROUTER_API_KEY` | API key from openrouter.ai |
| `GUILD_ID` | Your main server ID (for faster slash command sync) |
| `OWNER_ID` | Your Discord user ID (for admin dashboard access) |

### Required on Vercel (Dashboard)

| Variable | Description |
|---|---|
| `DISCORD_TOKEN` | Same bot token |
| `DISCORD_CLIENT_ID` | OAuth2 Client ID from Discord Developer Portal |
| `DISCORD_CLIENT_SECRET` | OAuth2 Client Secret |
| `DATABASE_URL` | Same Supabase connection string |
| `DASHBOARD_SECRET_KEY` | Random secret key for session encryption |
| `REDIRECT_URI` | `https://som-dvps.vercel.app/callback` |

---

*Documentation for Som DVPS Bot — Developed by Jose Botka*  
*Last updated: March 2026*
