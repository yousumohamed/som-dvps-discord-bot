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
        # 1 message per 5 seconds per user cooldown
        self.cooldowns = commands.CooldownMapping.from_cooldown(1, 5.0, commands.BucketType.user)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        # Ignore bot messages
        if message.author.bot:
            return

        # Must be in a guild
        if not message.guild:
            return

        settings = self.db.get_guild_settings(message.guild.id)

        # Check if AI is enabled and channel matches
        if not settings.ai_enabled or not settings.ai_channel_id:
            return

        if message.channel.id != settings.ai_channel_id:
            return

        # Check cooldown
        bucket = self.cooldowns.get_bucket(message)
        retry_after = bucket.update_rate_limit()
        if retry_after:
            await message.reply(
                f"⏳ Please wait {retry_after:.1f}s before talking to the AI again.",
                delete_after=3.0
            )
            return

        # Show typing indicator while processing
        async with message.channel.typing():
            try:
                response = await self.generate_ai_response(message, settings)

                # Discord has a 2000 character limit per message
                if len(response) > 2000:
                    for i in range(0, len(response), 1990):
                        await message.reply(response[i:i+1990])
                else:
                    await message.reply(response)

            except Exception as e:
                logger.error(f"AI response error: {e}", exc_info=True)
                await message.reply(f"❌ Internal error: `{type(e).__name__}: {e}`")

    async def generate_ai_response(self, message: discord.Message, settings) -> str:
        # --- Always read API key fresh from environment (NOT from Config class variable) ---
        api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if not api_key:
            return (
                "❌ **OPENROUTER_API_KEY is not set!**\n"
                "Go to your **Discloud panel → Environment Variables** and add:\n"
                "```\nOPENROUTER_API_KEY = sk-or-v1-your-key-here\n```\n"
                "Then **restart the bot**."
            )

        # Sanitize model — ensure it's a string and not empty
        model = (settings.ai_model or "mistralai/mistral-7b-instruct:free").strip()
        if not model:
            model = "mistralai/mistral-7b-instruct:free"

        # Build message history
        messages_to_send = []
        if settings.ai_memory_enabled:
            history = self.db.get_user_memory(message.guild.id, message.author.id)
            if isinstance(history, list):
                messages_to_send.extend(history)

        # Add current user message
        messages_to_send.append({"role": "user", "content": message.clean_content})

        # Trim to memory limit
        limit = max(1, int(settings.ai_memory_limit or 10))
        if len(messages_to_send) > limit:
            messages_to_send = messages_to_send[-limit:]

        # Build final payload with system prompt at the top
        system_prompt = (settings.ai_system_prompt or "You are a helpful assistant.").strip()
        api_messages = [{"role": "system", "content": system_prompt}] + messages_to_send

        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://som-dvps.vercel.app",
            "X-Title": "Som DVPS Discord Bot"
        }
        payload = {
            "model": model,
            "messages": api_messages
        }

        logger.info(f"[AI] Sending to OpenRouter | Guild: {message.guild.id} | Model: {model} | Messages: {len(api_messages)}")

        async with httpx.AsyncClient(timeout=40.0) as client:
            res = await client.post(url, headers=headers, json=payload)

        logger.info(f"[AI] OpenRouter response: HTTP {res.status_code}")

        if res.status_code != 200:
            try:
                error_data = res.json()
                error_msg = error_data.get("error", {}).get("message", res.text[:300])
            except Exception:
                error_msg = res.text[:300]
            return (
                f"❌ **OpenRouter Error ({res.status_code}):** {error_msg}\n\n"
                f"**Model used:** `{model}`\n"
                f"💡 Make sure your model name is correct and includes `:free` if using a free model."
            )

        try:
            data = res.json()
            response_text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, Exception) as e:
            logger.error(f"[AI] Failed to parse OpenRouter response: {e} | Body: {res.text[:500]}")
            return f"❌ Unexpected response from OpenRouter: `{res.text[:300]}`"

        # Save to memory
        if settings.ai_memory_enabled:
            messages_to_send.append({"role": "assistant", "content": response_text})
            if len(messages_to_send) > limit:
                messages_to_send = messages_to_send[-limit:]
            self.db.update_user_memory(message.guild.id, message.author.id, messages_to_send)

        return response_text


async def setup(bot):
    await bot.add_cog(AIChatbot(bot))
