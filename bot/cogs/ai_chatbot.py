import discord
from discord.ext import commands
import httpx
import logging
import asyncio
from bot.config import Config
from bot.database import db

logger = logging.getLogger(__name__)

class AIChatbot(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = db
        # 1 message per 5 seconds per user cooldown for AI system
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
            await message.reply(f"⏳ Please wait {retry_after:.1f}s before talking to the AI again.", delete_after=3.0)
            return
            
        # Processing typing indicator
        async with message.channel.typing():
            try:
                response = await self.generate_ai_response(message, settings)
                
                # Discord has a 2000 character limit per message
                if len(response) > 2000:
                    for i in range(0, len(response), 2000):
                        await message.reply(response[i:i+2000])
                else:
                    await message.reply(response)
                    
            except Exception as e:
                logger.error(f"AI response error: {e}")
                await message.reply("❌ Sorry, I encountered an error while communicating with the AI.")

    async def generate_ai_response(self, message: discord.Message, settings) -> str:
        # Load memory
        messages_to_send = []
        if settings.ai_memory_enabled:
            history = self.db.get_user_memory(message.guild.id, message.author.id)
            messages_to_send.extend(history)

        # Add current user message
        new_msg = {"role": "user", "content": message.clean_content}
        messages_to_send.append(new_msg)

        # Truncate to memory limit if necessary
        # We need to ensure we don't exceed the memory limit exactly
        limit = settings.ai_memory_limit
        if len(messages_to_send) > limit:
            messages_to_send = messages_to_send[-limit:]

        # Prepare final API payload including System Prompt
        api_messages = [
            {"role": "system", "content": settings.ai_system_prompt}
        ] + messages_to_send

        if not Config.OPENROUTER_API_KEY:
            return "❌ OpenRouter API key is not configured in the bot's environment variables."

        url = "https://openrouter.ai/api/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {Config.OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://discord.com", 
            "X-Title": "Som DVPS Discord Bot"
        }
        payload = {
            "model": settings.ai_model,
            "messages": api_messages
        }

        async with httpx.AsyncClient() as client:
            res = await client.post(url, headers=headers, json=payload, timeout=30.0)
            if res.status_code != 200:
                try:
                    error_data = res.json()
                    error_msg = error_data.get("error", {}).get("message", res.text)
                    return f"❌ **OpenRouter API Error ({res.status_code}):** {error_msg}"
                except Exception:
                    return f"❌ **OpenRouter API Error:** HTTP {res.status_code}"
            
            data = res.json()
            response_text = data["choices"][0]["message"]["content"]

        # Save to memory if enabled
        if settings.ai_memory_enabled:
            # We add the new assistant response to the buffer
            messages_to_send.append({"role": "assistant", "content": response_text})
            
            # Re-trim to limit
            if len(messages_to_send) > limit:
                messages_to_send = messages_to_send[-limit:]
                
            self.db.update_user_memory(message.guild.id, message.author.id, messages_to_send)

        return response_text


async def setup(bot):
    await bot.add_cog(AIChatbot(bot))
