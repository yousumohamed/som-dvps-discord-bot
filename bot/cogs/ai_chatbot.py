import discord
from discord.ext import commands
import httpx
import logging
import os

from bot.database import db

logger = logging.getLogger(__name__)

# Ordered list of fallback models to try if the configured one fails
# Last updated: 2026-08-29 — verified against OpenRouter /api/v1/models
FALLBACK_MODELS = [
    "google/gemma-4-26b-a4b-it:free",   # Google Gemma 4 26B — strong general model
    "nvidia/nemotron-3.5-lightning:free",  # NVIDIA lightweight chat model
    "minimax/minimax-m3:free",            # MiniMax M3 — capable multilingual model
    "nvidia/nemotron-3-super-120b-a12b:free",  # NVIDIA large model
    "google/gemma-4-31b-it:free",         # Google Gemma 4 31B
    "liquid/lfm-2.5-2.6b:free",           # Liquid LFM small fast model
    "nvidia/nemotron-3-ultra-550b-a55b:free",  # NVIDIA ultra large (may be slow)
]


class AIChatbot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = db
        self.cooldowns = commands.CooldownMapping.from_cooldown(1, 5.0, commands.BucketType.user)

    # ─── DEBUG COMMAND ───
    @commands.command(name="aitest")
    async def ai_test(self, ctx):
        """Debug command to test the AI system."""
        lines = []

        # API key
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        lines.append(f"{'✅' if api_key else '❌'} API key: `{'loaded (' + api_key[:10] + '...)' if api_key else 'MISSING'}`")

        # Database URL
        db_url = os.getenv("DATABASE_URL", "NOT SET - using SQLite fallback")
        db_short = db_url[:40] + "..." if len(db_url) > 40 else db_url
        lines.append(f"🗄️ DB: `{db_short}`")

        # Settings from DB
        settings = self.db.get_guild_settings(ctx.guild.id)
        lines.append(f"{'✅' if settings.ai_enabled else '❌'} ai_enabled: `{settings.ai_enabled}`")
        lines.append(f"📢 ai_channel_id: `{settings.ai_channel_id}`")
        lines.append(f"🤖 ai_model in DB: `{settings.ai_model}`")

        # Channel check
        if settings.ai_channel_id:
            ch = ctx.guild.get_channel(int(settings.ai_channel_id))
            lines.append(f"{'✅' if ch else '❌'} channel: `{'#' + ch.name if ch else 'NOT FOUND'}`")

        # Live API test
        if api_key:
            working = None
            for model in FALLBACK_MODELS:
                try:
                    async with httpx.AsyncClient(timeout=15.0) as client:
                        r = await client.post(
                            "https://openrouter.ai/api/v1/chat/completions",
                            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                            json={"model": model, "messages": [{"role": "user", "content": "say ok"}]}
                        )
                    if r.status_code == 200:
                        reply = r.json()["choices"][0]["message"]["content"][:30]
                        lines.append(f"✅ Working model: `{model}` → `{reply}`")
                        working = model
                        break
                    else:
                        lines.append(f"❌ `{model}` → {r.status_code}")
                except Exception as e:
                    lines.append(f"❌ `{model}` → `{e}`")

            if working:
                # Auto-fix the DB model if it's wrong
                stored = (settings.ai_model or "").strip()
                if stored != working:
                    self.db.update_guild_settings(ctx.guild.id, ai_model=working)
                    lines.append(f"🔧 Auto-fixed DB model to: `{working}`")

        await ctx.send("\n".join(lines))

    # ─── MAIN AI LISTENER ───
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot:
            return
        if not message.guild:
            return

        try:
            settings = self.db.get_guild_settings(message.guild.id)
        except Exception as e:
            logger.error(f"[AI] DB error: {e}")
            return

        if not settings.ai_enabled:
            return
        if not settings.ai_channel_id:
            return
        if message.channel.id != int(settings.ai_channel_id):
            return

        bucket = self.cooldowns.get_bucket(message)
        retry_after = bucket.update_rate_limit()
        if retry_after:
            await message.reply(f"⏳ Wait `{retry_after:.1f}s`.", delete_after=3.0)
            return

        async with message.channel.typing():
            try:
                response = await self._call_openrouter(message, settings)
                if len(response) > 2000:
                    for i in range(0, len(response), 1990):
                        await message.reply(response[i:i+1990])
                else:
                    await message.reply(response)
            except Exception as e:
                logger.error(f"[AI] Error: {e}", exc_info=True)
                await message.reply(f"❌ Error: `{e}`")

    async def _call_openrouter(self, message, settings) -> str:
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if not api_key:
            return "❌ OPENROUTER_API_KEY not set. Type `!aitest` to diagnose."

        system_prompt = (settings.ai_system_prompt or "You are a helpful assistant.").strip()
        limit = max(1, int(settings.ai_memory_limit or 10))

        messages_to_send = []
        if settings.ai_memory_enabled:
            history = self.db.get_user_memory(message.guild.id, message.author.id)
            if isinstance(history, list):
                messages_to_send.extend(history)

        messages_to_send.append({"role": "user", "content": message.clean_content})
        if len(messages_to_send) > limit:
            messages_to_send = messages_to_send[-limit:]

        api_messages = [{"role": "system", "content": system_prompt}] + messages_to_send

        # Build model priority list: DB model first, then fallbacks
        stored_model = (settings.ai_model or "").strip()
        models_to_try = [stored_model] if stored_model else []
        for m in FALLBACK_MODELS:
            if m not in models_to_try:
                models_to_try.append(m)

        last_error = "Unknown error"
        for model in models_to_try:
            try:
                logger.info(f"[AI] Trying model: {model}")
                async with httpx.AsyncClient(timeout=40.0) as client:
                    res = await client.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                            "HTTP-Referer": "https://som-dvps.vercel.app",
                            "X-Title": "Som DVPS Bot"
                        },
                        json={"model": model, "messages": api_messages}
                    )

                if res.status_code == 200:
                    try:
                        response_text = res.json()["choices"][0]["message"]["content"]
                    except Exception:
                        continue

                    # If a fallback model worked, auto-update the DB
                    if model != stored_model:
                        logger.info(f"[AI] Auto-switching model to {model}")
                        self.db.update_guild_settings(message.guild.id, ai_model=model)

                    # Save memory
                    if settings.ai_memory_enabled:
                        messages_to_send.append({"role": "assistant", "content": response_text})
                        if len(messages_to_send) > limit:
                            messages_to_send = messages_to_send[-limit:]
                        self.db.update_user_memory(message.guild.id, message.author.id, messages_to_send)

                    return response_text

                else:
                    try:
                        err = res.json().get("error", {}).get("message", res.text[:100])
                    except Exception:
                        err = res.text[:100]
                    last_error = f"{res.status_code}: {err}"
                    logger.warning(f"[AI] Model {model} failed: {last_error}")
                    continue

            except Exception as e:
                last_error = str(e)
                logger.warning(f"[AI] Model {model} exception: {e}")
                continue

        return f"❌ All AI models failed. Last error: `{last_error}`\nType `!aitest` to check status."


async def setup(bot):
    await bot.add_cog(AIChatbot(bot))
