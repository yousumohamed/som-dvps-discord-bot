# Bug Fix: Inactive Servers Issue

## Problem
All servers were showing as "Inactive" with "Invite Bot" buttons, even when the bot was already in those servers.

## Root Causes
There were **two bugs** causing this issue:

### 1. Variable Name Mismatch
- **Backend** (`dashboard/main.py` line 228): Was passing `known_guilds` to the template
- **Template** (`dashboard.html` line 119, 141): Was checking for `bot_guilds`
- **Result**: The template couldn't find the variable, so all servers appeared inactive

### 2. Type Mismatch
- **Backend**: `fetch_bot_guilds()` returns a **set of integers** (`{int(g["id"]) for g in guilds}`)
- **Template**: `guild.id` from Discord API is a **string**
- **Comparison**: `"123456789" in {123456789}` → Always `False`
- **Result**: Even with the correct variable name, the comparison would fail

## Solutions Applied

### Fix 1: Renamed Variable (dashboard/main.py)
```python
# Before:
known_guilds = await fetch_bot_guilds()
return templates.TemplateResponse("dashboard.html", {
    "known_guilds": known_guilds,
    ...
})

# After:
bot_guilds = await fetch_bot_guilds()
return templates.TemplateResponse("dashboard.html", {
    "bot_guilds": bot_guilds,
    ...
})
```

### Fix 2: Type Conversion (dashboard.html)
```jinja2
# Before:
{% if guild.id in bot_guilds %}

# After:
{% if guild.id|int in bot_guilds %}
```

The `|int` filter converts the string ID to an integer before comparison.

## Testing
After these fixes:
1. Servers where the bot is present will show **"Active"** badge (green)
2. **"Manage Settings"** button will appear for active servers
3. Servers without the bot will show **"Inactive"** badge (red)
4. **"Invite Bot"** button will appear for inactive servers

## Deployment
```bash
git add .
git commit -m "Fix inactive servers bug: variable name and type mismatch"
git push
```

Restart the application after deployment for changes to take effect.
