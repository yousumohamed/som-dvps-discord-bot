
import discord
from discord.ext import commands, tasks
import logging
import httpx
import datetime
from bot.database import db

logger = logging.getLogger(__name__)

class StatusMonitor(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_status_task.start()

    def cog_unload(self):
        self.check_status_task.cancel()

    @tasks.loop(minutes=2)
    async def check_status_task(self):
        """Periodically check the status of configured URLs."""
        try:
            settings_list = self.bot.db.get_all_guild_settings()
            
            for settings in settings_list:
                if not settings.monitor_enabled or not settings.monitor_url or not settings.monitor_channel_id:
                    continue

                guild = self.bot.get_guild(settings.guild_id)
                if not guild:
                    continue
                    
                channel = guild.get_channel(settings.monitor_channel_id)
                if not channel:
                    continue

                # Check URL
                is_up = await self.ping_url(settings.monitor_url)
                
                # If status changed
                if is_up != settings.monitor_last_status:
                    await self.send_alert(channel, settings, is_up)
                    # Update DB
                    self.bot.db.update_guild_settings(settings.guild_id, monitor_last_status=is_up)

        except Exception as e:
            logger.error(f"Error in status monitor task: {e}")

    async def ping_url(self, url: str) -> bool:
        """Ping the URL and return True if 200 OK."""
        try:
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
                
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                response = await client.get(url)
                return 200 <= response.status_code < 300
        except Exception:
            return False

    async def send_alert(self, channel, settings, is_up: bool):
        """Send the alert embed matching the user's design."""
        
        # Colors: Red for Down, Green for Up
        color = 0xef4444 if not is_up else 0x22c55e
        
        # Title
        status_text = "Operational" if is_up else "Down"
        title_icon = "🟢" if is_up else "🔴"
        title = f"{title_icon} Alert: Service is {status_text}" if not is_up else f"{title_icon} Resolved: Service is {status_text}"
        
        embed = discord.Embed(
            title=title,
            color=color,
            timestamp=datetime.datetime.utcnow()
        )
        
        # Design matching the user's image
        current_time = datetime.datetime.utcnow().strftime("%A, %B %d, %Y at %I:%M %p")
        
        embed.add_field(name="Service", value=settings.monitor_url, inline=False)
        embed.add_field(name="Status", value=f"{title_icon} {status_text}", inline=False)
        
        if not is_up:
            embed.add_field(name="Cause", value="Missed heartbeat", inline=False)
        
        embed.add_field(name="Time", value=f"{current_time}", inline=False)
        embed.add_field(name="Detected", value=datetime.datetime.utcnow().strftime("%I:%M %p"), inline=False)
        
        embed.set_footer(text=f"Service Monitor • {datetime.datetime.utcnow().strftime('%m/%d/%y, %I:%M %p')}")

        content = ""
        if settings.monitor_role_id:
            content = f"<@&{settings.monitor_role_id}>"

        await channel.send(content=content, embed=embed)

async def setup(bot):
    await bot.add_cog(StatusMonitor(bot))
