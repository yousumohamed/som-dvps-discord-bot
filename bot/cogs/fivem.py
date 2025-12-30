
import discord
from discord.ext import commands, tasks
import json
import logging
import asyncio
import httpx
from datetime import datetime
from bot.database import db

logger = logging.getLogger("fivem")

class FiveM(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = db
        self.update_stats.start()

    def cog_unload(self):
        self.update_stats.cancel()

    @tasks.loop(minutes=1)
    async def update_stats(self):
        """Loop to update server stats."""
        # This loop needs to iterate primarily over guilds that have this enabled.
        # Since we don't have a direct "get_all_guilds_with_fivem" method in DB class,
        # we will iterate over bot guilds and check settings. Efficient? No. 
        # But works for small scale. Ideally, we add a DB method for this.
        
        # Optimization: We should really add get_fivem_guilds() to Database class. 
        # For now, let's just query all guilds the bot knows about.
        try:
            if not self.bot.guilds:
                return

            for guild in self.bot.guilds:
                settings = self.db.get_guild_settings(guild.id)
                if not settings.fivem_live_stats_enabled or not settings.fivem_endpoint:
                    continue
                
                if not settings.fivem_channel_id:
                    continue

                channel = guild.get_channel(settings.fivem_channel_id)
                if not channel:
                    continue

                # Fetch Status
                stats = await self.fetch_server_stats(settings.fivem_config, settings.fivem_endpoint)
                
                # Build Embed
                embed = self.build_status_embed(stats, guild, settings)
                
                # Send or Edit
                if settings.fivem_message_id:
                    try:
                        message = await channel.fetch_message(settings.fivem_message_id)
                        await message.edit(embed=embed)
                    except discord.NotFound:
                        # Message deleted, send new one
                        msg = await channel.send(embed=embed)
                        self.db.update_guild_settings(guild.id, fivem_message_id=msg.id)
                    except Exception as e:
                        logger.error(f"Failed to edit fivem message: {e}")
                else:
                    try:
                        msg = await channel.send(embed=embed)
                        self.db.update_guild_settings(guild.id, fivem_message_id=msg.id)
                    except Exception as e:
                        logger.error(f"Failed to send fivem message: {e}")

        except Exception as e:
            logger.error(f"Error in update_stats loop: {e}")

    @update_stats.before_loop
    async def before_update_stats(self):
        await self.bot.wait_until_ready()

    async def fetch_server_stats(self, config_type, endpoint):
        """Fetch server stats from FiveM API or Direct Info."""
        if config_type == "cfx_code":
            url = f"https://servers-frontend.fivem.net/api/servers/single/{endpoint}"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(url, headers=headers, timeout=5.0)
                    if response.status_code == 200:
                        data = response.json()
                        return {
                            "online": True,
                            "players": data["Data"]["clients"],
                            "max_players": data["Data"]["sv_maxclients"],
                            "hostname": data["Data"]["hostname"],
                            "game": data["Data"]["vars"].get("gamename", "FiveM"),
                            "map": data["Data"]["mapname"],
                            "connect": f"connect {endpoint}"
                        }
                    else:
                        return {"online": False}
            except Exception as e:
                logger.warning(f"Failed to fetch CFX stats for {endpoint}: {e}")
                return {"online": False}
        else:
            # Direct IP not fully implemented in this snippet, defaulting to offline for safety
            # Requires querying info.json
            return {"online": False, "note": "Direct IP not supported yet"}

    def build_status_embed(self, stats, guild, settings):
        if stats.get("online"):
            color = discord.Color.green()
            status_text = "🟢 Online"
            desc = f"**{stats['hostname']}**"
        else:
            color = discord.Color.red()
            status_text = "🔴 Offline"
            desc = "Server is currently offline."

        embed = discord.Embed(
            title=f"Server Status - {stats.get('game', 'FiveM')}",
            description=desc,
            color=color,
            timestamp=datetime.utcnow()
        )
        
        embed.add_field(name="STATUS", value=status_text, inline=True)
        
        if stats.get("online"):
            embed.add_field(name="PLAYERS", value=f"{stats['players']}/{stats['max_players']}", inline=True)
            embed.add_field(name="MAP", value=stats['map'], inline=True)
            
            # F8 Connect Command
            code_block = f"```\n{stats['connect']}\n```"
            embed.add_field(name="F8 CONNECT COMMAND", value=code_block, inline=False)
            
        embed.set_footer(text=f"Last Updated • {guild.name}")
        
        # Add a thumbnail if configured in settings (using welcome_image for now as generic)
        if settings.welcome_thumbnail_url:
            embed.set_thumbnail(url=settings.welcome_thumbnail_url)
            
        return embed

    @commands.group(name="fivem", invoke_without_command=True)
    @commands.has_permissions(administrator=True)
    async def fivem(self, ctx):
        """FiveM server status commands."""
        await ctx.send_help(ctx.command)

    @fivem.command(name="setup")
    @commands.has_permissions(administrator=True)
    async def fivem_setup(self, ctx, cfx_code: str):
        """Setup the FiveM status channel. Usage: !fivem setup <cfx_code>"""
        self.db.update_guild_settings(
            ctx.guild.id, 
            fivem_config="cfx_code", 
            fivem_endpoint=cfx_code, 
            fivem_channel_id=ctx.channel.id,
            fivem_live_stats_enabled=True,
            fivem_message_id=None # Reset message to force send new one
        )
        await ctx.send(f"✅ FiveM status setup for code `{cfx_code}` in this channel. Waiting for next update loop...")

async def setup(bot):
    await bot.add_cog(FiveM(bot))
