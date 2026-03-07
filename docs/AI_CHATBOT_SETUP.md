# 🤖 AI Chatbot Setup Guide

This guide explains how to configure and use the AI Chatbot feature in your **Som DVPS Discord Bot**.

---

## 📋 Table of Contents

1. [How It Works](#how-it-works)
2. [Requirements](#requirements)
3. [Step 1 — Get an OpenRouter API Key](#step-1--get-an-openrouter-api-key)
4. [Step 2 — Add the API Key to Your Bot](#step-2--add-the-api-key-to-your-bot)
5. [Step 3 — Enable AI in Your Dashboard](#step-3--enable-ai-in-your-dashboard)
6. [Step 4 — Configure the AI Settings](#step-4--configure-the-ai-settings)
7. [Available Free Models](#available-free-models)
8. [Memory System Explained](#memory-system-explained)
9. [Troubleshooting](#troubleshooting)

---

## ⚙️ How It Works

```
User sends message in Discord
        ↓
Bot checks: Is AI enabled for this server?
        ↓
Bot checks: Is this the correct AI channel?
        ↓
Bot loads chat history from database (if memory enabled)
        ↓
Bot sends message + history → OpenRouter API
        ↓
OpenRouter calls the AI model (e.g. Mistral 7B)
        ↓
Bot receives the response and replies in Discord
        ↓
Bot saves conversation to database (for future context)
```

The bot runs on **Discloud** and the dashboard runs on **Vercel**. Both share the same **Supabase PostgreSQL** database. You configure the AI through your dashboard at `https://som-dvps.vercel.app`.

---

## ✅ Requirements

| Requirement | Where to get it |
|---|---|
| Discord Bot running on Discloud | Already set up |
| Supabase database connected | Already set up |
| OpenRouter API Key | https://openrouter.ai |
| Dashboard deployed on Vercel | Already set up |

---

## Step 1 — Get an OpenRouter API Key

1. Go to **[https://openrouter.ai](https://openrouter.ai)**
2. Click **Sign In** → use Google or GitHub
3. After logging in, go to **Keys** in the left sidebar
4. Click **Create Key**
5. Give it a name like `Som DVPS Discord Bot`
6. Copy the key — it starts with `sk-or-v1-...`

> **Note:** OpenRouter gives you free credits to start. The free models (ending in `:free`) require **no payment** and work out of the box.

---

## Step 2 — Add the API Key to Your Bot

### On Discloud (for the Discord Bot)

1. Go to the **[Discloud Panel](https://discloud.com/dashboard)**
2. Click on your bot app
3. Go to **Environment Variables** (`.env` section)
4. Add a new variable:
   ```
   OPENROUTER_API_KEY = sk-or-v1-your-key-here
   ```
5. **Restart** your bot

### On Vercel (for the Dashboard — optional but recommended)

The dashboard itself doesn't call OpenRouter directly, but having a backup is good:

1. Go to **[Vercel Dashboard](https://vercel.com/dashboard)**
2. Click on your project `som-dvps`
3. Go to **Settings → Environment Variables**
4. Add:
   ```
   OPENROUTER_API_KEY = sk-or-v1-your-key-here
   ```
5. Click **Save** — Vercel will auto-redeploy

---

## Step 3 — Enable AI in Your Dashboard

1. Open your browser and go to: **https://som-dvps.vercel.app**
2. Log in with your Discord account
3. Click on the server you want to enable AI for
4. In the server page, find the **"AI Chatbot"** card
5. Click **"Configure"** to open the AI settings page

---

## Step 4 — Configure the AI Settings

On the **AI Settings page** (`/server/{id}/ai-settings`), you will see:

### 🔘 Enable AI Chatbot
Toggle this **ON** to activate the chatbot.

---

### 📢 AI Channel
Select which channel the bot will read and reply in.

> ⚠️ **Important:** The bot will **ONLY** respond to messages in this specific channel. Users in other channels will be ignored entirely.

**Tip:** Create a dedicated channel like `#ai-chat` or `#ask-bot` for this.

---

### 🧠 OpenRouter Model
Enter the AI model name. Use this exact format:

```
mistralai/mistral-7b-instruct:free
```

See the [Available Free Models](#available-free-models) section below for more options.

---

### 💬 System Prompt
This defines the **personality** and **rules** for your AI bot.

**Example prompts:**

```
You are a helpful and friendly assistant for our gaming community. 
Keep your answers short. Do not discuss anything off-topic.
```

```
You are a support bot for our server. Help users with questions 
about our rules and events. Creator is Jose Botka.
```

```
You are a funny and sarcastic assistant. You love memes and 
respond in a casual Discord style.
```

---

### 💾 Enable Context Memory
When turned **ON**, the bot will remember previous messages in the conversation.

This allows multi-turn conversations like:
```
User: What is Python?
Bot: Python is a programming language...

User: What can I build with it?
Bot: Based on our conversation, you can build...  ← References previous message
```

---

### 🔢 Memory Message Limit
How many past messages to send to the AI as context.

| Setting | Effect |
|---|---|
| `5` | Light context, fast responses, lower token cost |
| `10` | *(Default)* Good balance |
| `20` | Rich context, slower for complex models |
| `50` | Maximum — only use with powerful models |

---

### 💾 Save Settings
Click **"Save AI Settings"** at the bottom to apply all changes.

---

## 🆓 Available Free Models

These models work on OpenRouter completely **free of charge**:

| Model Name | Speed | Quality | Best For |
|---|---|---|---|
| `mistralai/mistral-7b-instruct:free` | ⚡ Fast | ⭐⭐⭐ | General chat |
| `google/gemma-3-27b-it:free` | 🐢 Medium | ⭐⭐⭐⭐ | Complex questions |
| `deepseek/deepseek-r1:free` | 🐢 Slow | ⭐⭐⭐⭐⭐ | Reasoning / coding |
| `meta-llama/llama-3.2-3b-instruct:free` | ⚡ Fast | ⭐⭐ | Simple responses |
| `nousresearch/hermes-3-llama-3.1-405b:free` | 🐢 Slow | ⭐⭐⭐⭐⭐ | High quality |

> **Tip:** If you see an error like `No endpoints found`, your model name is likely wrong. Double check it includes `:free` at the end.

To browse all free models: **[openrouter.ai/models?order=top-weekly&supported_parameters=free](https://openrouter.ai/models?order=top-weekly&supported_parameters=free)**

---

## 🧠 Memory System Explained

The bot stores chat history per **user per server** in your Supabase database.

```
Database Table: user_memory
  - guild_id  → Which Discord server
  - user_id   → Which Discord user  
  - messages  → JSON array of chat history
```

Each user has their **own separate memory**. User A's conversation does not mix with User B's.

### Memory is trimmed automatically
If the conversation exceeds your Memory Limit, older messages are removed from the front. The AI always sees the most recent N messages.

---

## ❌ Troubleshooting

### Bot says "Sorry, I encountered an error"
Since the recent fix, the bot will now tell you the **exact error** like:

```
❌ OpenRouter API Error (404): No endpoints found...
```

Common causes:
| Error Code | Cause | Fix |
|---|---|---|
| `401` | Invalid API Key | Re-check `OPENROUTER_API_KEY` in Discloud env vars |
| `404` | Wrong model name | Add `:free` suffix → `mistralai/mistral-7b-instruct:free` |
| `429` | Rate limited | Wait a few seconds and try again |
| `402` | Out of credits | Top up credits at openrouter.ai or use a `:free` model |

---

### Bot doesn't reply at all
1. Make sure **AI is toggled ON** in dashboard settings
2. Make sure you are messaging in the **correct AI channel** selected in settings
3. Make sure your Discloud bot is **online and running** (check Discloud panel)
4. Check that `OPENROUTER_API_KEY` is set in Discloud **Environment Variables**

---

### Bot replies in the wrong channel
You selected the wrong channel in AI Settings. Go back to the dashboard and select the correct channel.

---

### Memory not working
1. Make sure **Enable Context Memory** is toggled ON
2. Wait — memory is saved **after** the first reply, so the second message is the first one with memory context

---

## 🔐 Security Notes

- Your OpenRouter API key is stored in Discloud environment variables — never in your code or GitHub repository
- Each user's memory is isolated — users cannot see each other's conversation history
- The bot only replies in the configured channel, preventing spam across your server

---

*Documentation for Som DVPS Bot — AI Chatbot Feature*
