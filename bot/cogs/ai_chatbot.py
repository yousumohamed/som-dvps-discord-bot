import discord
from discord.ext import commands
import httpx
import logging
import os

logger = logging.getLogger(__name__)


class AIChatbot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cooldowns = commands.CooldownMapping.from_cooldown(1, 5.0, commands.BucketType.user)

    # ─────────────────────────────────────────────────────────────────
    # DEBUG COMMAND — type !aitest in any channel to diagnose problems
    # ─────────────────────────────────────────────────────────────────
    @commands.command(name="aitest")
    @commands.is_owner()
    async def ai_test(self, ctx):
        """Owner-only debug command to test AI system end to end."""
        lines = []

        # 1. Check API key
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if api_key:
            lines.append(f"✅ OPENROUTER_API_KEY loaded: `{api_key[:12]}...{api_key[-6:]}`")
        else:
            lines.append("❌ OPENROUTER_API_KEY is **MISSING** from environment!")

        # 2. Check DB settings
        from bot.database import db
        settings = db.get_guild_settings(ctx.guild.id)
        lines.append(f"✅ DB ai_enabled: `{settings.ai_enabled}`")
        lines.append(f"✅ DB ai_channel_id: `{settings.ai_channel_id}`")
        lines.append(f"✅ DB ai_model: `{settings.ai_model}`")

        # 3. Check channel
        if settings.ai_channel_id:
            ch = ctx.guild.get_channel(int(settings.ai_channel_id))
            if ch:
                lines.append(f"✅ AI channel found: `#{ch.name}` (ID: {ch.id})")
            else:
                lines.append(f"❌ Channel ID `{settings.ai_channel_id}` not found in this server!")
        else:
            lines.append("❌ No AI channel set in database!")

        # 4. Test actual API call
        if api_key:
            try:
                async with httpx.AsyncClient(timeout=20.0) as client:
                    res = await client.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": settings.ai_model or "mistralai/mistral-7b-instruct:free",
                            "messages": [{"role": "user", "content": "Say hi in one word."}]
                        }
                    )
                if res.status_code == 200:
                    reply = res.json()["choices"][0]["message"]["content"]
                    lines.append(f"✅ OpenRouter API works! Test reply: `{reply[:80]}`")
                else:
                    err = res.json().get("error", {}).get("message", res.text[:200])
                    lines.append(f"❌ OpenRouter API Error `{res.status_code}`: {err}")
            except Exception as e:
                lines.append(f"❌ API call failed: `{e}`")

        await ctx.send("\n".join(lines))

    # ─────────────────────────────────────────────────────────────────
    # AI MESSAGE LISTENER
    # ─────────────────────────────────────────────────────────────────
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Ignore bots
        if message.author.bot:
            return

        # Must be in a guild
        if not message.guild:
            return

        from bot.database import db
        settings = db.get_guild_settings(message.guild.id)

        # AI must be enabled
        if not settings.ai_enabled:
            return

        # Must have a channel configured
        if not settings.ai_channel_id:
            return

        # Must be the right channel
        if message.channel.id != int(settings.ai_channel_id):
            return

        # Cooldown check
        bucket = self.cooldowns.get_bucket(message)
        retry_after = bucket.update_rate_limit()
        if retry_after:
            await message.reply(
                f"⏳ Please wait `{retry_after:.1f}s` before talking to the AI again.",
                delete_after=3.0
            )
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
                logger.error(f"[AI] Unexpected error: {e}", exc_info=True)
                await message.reply(f"❌ Unexpected error: `{type(e).__name__}: {e}`")

    async def _call_openrouter(self, message: discord.Message, settings) -> str:
        from bot.database import db

        # Always read key fresh from env — NOT from cached Config class variable
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        logger.info(f"[AI] API key present: {bool(api_key)}")

        if not api_key:
            return (
                "❌ **OPENROUTER_API_KEY is not set on Discloud!**\n"
                "Run `!aitest` as the bot owner to debug, or check your Discloud `.env` file."
            )

        model = (settings.ai_model or "mistralai/mistral-7b-instruct:free").strip()
        system_prompt = (settings.ai_system_prompt or "You are a helpful assistant.").strip()
        limit = max(1, int(settings.ai_memory_limit or 10))

        # Build messages
        messages_to_send = []
        if settings.ai_memory_enabled:
            history = db.get_user_memory(message.guild.id, message.author.id)
            if isinstance(history, list):
                messages_to_send.extend(history)

        messages_to_send.append({"role": "user", "content": message.clean_content})

        if len(messages_to_send) > limit:
            messages_to_send = messages_to_send[-limit:]

        api_messages = [{"role": "system", "content": system_prompt}] + messages_to_send

        logger.info(f"[AI] Calling OpenRouter | model={model} | msgs={len(api_messages)} | guild={message.guild.id}")

        async with httpx.AsyncClient(timeout=40.0) as client:
            res = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://som-dvps.vercel.app",
                    "X-Title": "Som DVPS Discord Bot"
                },
                json={"model": model, "messages": api_messages}
            )

        logger.info(f"[AI] OpenRouter response: HTTP {res.status_code}")

        if res.status_code != 200:
            try:
                error_msg = res.json().get("error", {}).get("message", res.text[:300])
            except Exception:
                error_msg = res.text[:300]
            return (
                f"❌ **OpenRouter Error ({res.status_code}):** {error_msg}\n"
                f"Model: `{model}` — make sure it ends with `:free` for free models."
            )

        try:
            response_text = res.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return f"❌ Failed to parse response: `{e}` | Body: `{res.text[:200]}`"

        # Save memory
        if settings.ai_memory_enabled:
            messages_to_send.append({"role": "assistant", "content": response_text})
            if len(messages_to_send) > limit:
                messages_to_send = messages_to_send[-limit:]
            db.update_user_memory(message.guild.id, message.author.id, messages_to_send)

        return response_text


async def setup(bot):
    await bot.add_cog(AIChatbot(bot))
