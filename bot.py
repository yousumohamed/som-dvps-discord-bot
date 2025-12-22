import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")

if not TOKEN:
    print("❌ DISCORD_TOKEN was not found in the .env file")
    exit()

# Intents
intents = discord.Intents.default()
intents.message_content = True

# Bot instance
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ Bot is online as: {bot.user}")

@bot.command()
async def hello(ctx):
    await ctx.send("Hello 👋")

# Run the bot
bot.run(TOKEN)
