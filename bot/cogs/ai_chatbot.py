import discord
from discord.ext import commands
import httpx
import logging
import os

from bot.database import db

logger = logging.getLogger(__name__)


class AIChatbot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = db
        self.cooldowns = commands.CooldownMapping.from_cooldown(1, 5.0, commands.BucketType.user)

    # ─── DEBUG COMMAND (anyone can run it) ───
    @commands.command(name="aitest")
    async def ai_test(self, ctx):
        """Debug command to test the AI system."""
        lines = []

        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if api_key:
            lines.append(f"✅ API key loaded: `{api_key[:10]}...`")
        else:
            lines.append("❌ OPENROUTER_API_KEY is **NOT SET** in environment!")

        settings = self.db.get_guild_settings(ctx.guild.id)
        lines.append(f"DB ai_enabled = `{settings.ai_enabled}`")
        lines.append(f"DB ai_channel_id = `{settings.ai_channel_id}`")
        lines.append(f"DB ai_model = `{settings.ai_model}`")

        if settings.ai_channel_id:
            ch = ctx.guild.get_channel(int(settings.ai_channel_id))
            lines.append(f"Channel = `{'#' + ch.name if ch else 'NOT FOUND'}`")

        if api_key:
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    r = await client.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                        json={"model": "nvidia/nemotron-3-nano-30b-a3b:free",
                              "messages": [{"role": "user", "content": "Say hi."}]}
                    )
                if r.status_code == 200:
                    reply = r.json()["choices"][0]["message"]["content"]
                    lines.append(f"✅ API test reply: `{reply[:80]}`")
                else:
                    lines.append(f"❌ API error {r.status_code}: `{r.text[:200]}`")
            except Exception as e:
                lines.append(f"❌ API call exception: `{e}`")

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
            logger.error(f"[AI] DB error fetching settings: {e}")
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
            await message.reply(f"⏳ Wait `{retry_after:.1f}s` before talking to the AI.", delete_after=3.0)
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
            return "❌ OPENROUTER_API_KEY missing on Discloud. Type `!aitest` to debug."

        model = (settings.ai_model or "nvidia/nemotron-3-nano-30b-a3b:free").strip()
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

        logger.info(f"[AI] → OpenRouter | model={model} | guild={message.guild.id}")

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

        logger.info(f"[AI] ← OpenRouter HTTP {res.status_code}")

        if res.status_code != 200:
            try:
                err = res.json().get("error", {}).get("message", res.text[:300])
            except Exception:
                err = res.text[:300]
            return f"❌ OpenRouter {res.status_code}: {err}\nModel: `{model}`"

        try:
            response_text = res.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return f"❌ Parse error: `{e}` | `{res.text[:200]}`"

        if settings.ai_memory_enabled:
            messages_to_send.append({"role": "assistant", "content": response_text})
            if len(messages_to_send) > limit:
                messages_to_send = messages_to_send[-limit:]
            self.db.update_user_memory(message.guild.id, message.author.id, messages_to_send)

        return response_text


async def setup(bot):
    await bot.add_cog(AIChatbot(bot))
