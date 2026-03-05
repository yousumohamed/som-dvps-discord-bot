
# 🤖 How to Create Commands for Your Bot

This guide explains how to add new slash commands to your bot.

## 📁 File Structure
Commands are organized into **Cogs** (Categories) inside `bot/cogs/`.
Existing categories:
- `moderation.py` (Ban, Kick)
- `utility.py` (Ping, Help)
- `admin.py` (Setup)
- `giveaways.py`
- ...

## ⚡ Creating a Simple Command

1.  **Open or Create a file** in `bot/cogs/`. For a general command, use `bot/cogs/utility.py`.
2.  **Add the command function** inside the class.

### Example: "Hello" Command
Add this code inside the `Utility` class in `bot/cogs/utility.py`:

```python
    @app_commands.command(name="hello", description="Says hello to you!")
    async def hello(self, interaction: discord.Interaction):
        # Respond to the user
        await interaction.response.send_message(f"Hello, {interaction.user.mention}! 👋")
```

## 🧠 Creating a New Category (New File)

If you want to make a whole new category (e.g., `fun.py`):

1.  Create `bot/cogs/fun.py`
2.  Add this template code:

```python
import discord
from discord import app_commands
from discord.ext import commands
from bot.utils.checks import is_command_enabled

class Fun(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="meme", description="Send a random meme")
    @is_command_enabled()
    async def meme(self, interaction: discord.Interaction):
        # Your specific code here
        await interaction.response.send_message("Imagine a funny meme here! 🤣")

async def setup(bot):
    await bot.add_cog(Fun(bot))
```

3.  **Register the new file**:
    Go to `bot/main.py` and add `'bot.cogs.fun'` to the `cogs` list in the `setup_hook` function.

## 🚀 Creating an Advanced Command (with Options)

If you want inputs (like `/say message:Hello`):

```python
    @app_commands.command(name="say", description="Make the bot say something")
    @app_commands.describe(message="The text you want the bot to say")
    async def say(self, interaction: discord.Interaction, message: str):
        await interaction.response.send_message(f"Bot says: {message}")
```

## 🔄 Updating Commands
After adding code:
1.  **Restart the bot**.
2.  The commands will sync automatically. If you have `GUILD_ID` set in your `.env`, it will be instant. If not, it may take up to 1 hour global


```Hey its me jose.bot```