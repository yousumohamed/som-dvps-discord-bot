"""
Giveaway cog for managing giveaways.
"""

import discord
from discord import app_commands
from discord.ext import commands, tasks
import asyncio
import random
import logging
from datetime import datetime, timedelta
import json

from bot.utils.helpers import parse_duration, format_duration
from bot.utils.embeds import create_base_embed, create_error_embed, create_success_embed
from bot.utils.checks import is_admin
from bot.database import Giveaway
from bot.config import Config

logger = logging.getLogger(__name__)

class GiveawayView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot
        self.db = bot.db

    @discord.ui.button(style=discord.ButtonStyle.success, label="Enter", emoji="🎉", custom_id="giveaway_join")
    async def join_giveaway(self, interaction: discord.Interaction, button: discord.ui.Button):
        # 1. Check if giveaway exists
        logger.info(f"Giveaway join button clicked by {interaction.user.id} for message {interaction.message.id}")
        session = self.db.get_session()
        try:
            giveaway = session.query(Giveaway).filter_by(message_id=interaction.message.id).first()
            if not giveaway or giveaway.ended:
                logger.warning(f"Giveaway not found or ended for message {interaction.message.id}")
                await interaction.response.send_message("This giveaway has ended or does not exist.", ephemeral=True)
                return

            # 2. Check if user already joined
            entrants = json.loads(giveaway.entrants) if giveaway.entrants else []
            if interaction.user.id in entrants:
                # Optional: Allow leaving? For now, just say joined.
                await interaction.response.send_message("You have already entered this giveaway!", ephemeral=True)
                return
            
            # 3. Add user
            entrants.append(interaction.user.id)
            giveaway.entrants = json.dumps(entrants)
            session.commit()
            
            logger.info(f"User {interaction.user.id} successfully entered giveaway {giveaway.id}")
            await interaction.response.send_message("🎉 You have successfully entered the giveaway!", ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error joining giveaway: {e}", exc_info=True)
            await interaction.response.send_message("An error occurred while joining.", ephemeral=True)
        finally:
            session.close()

    @discord.ui.button(style=discord.ButtonStyle.secondary, label="View Giveaway", custom_id="giveaway_view", disabled=True)
    async def view_giveaway(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Just a placeholder visual button as per design
        pass

class Giveaways(commands.Cog):
    """Giveaway commands."""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        self.check_giveaways.start()
    
    async def cog_load(self):
        # Register persistent view
        self.bot.add_view(GiveawayView(self.bot))

    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        """Log all interactions for debugging."""
        if interaction.type == discord.InteractionType.component:
            custom_id = interaction.data.get("custom_id", "")
            logger.info(f"[INTERACTION] Received component interaction: {custom_id} from user {interaction.user.id}")
            if custom_id.startswith("giveaway_"):
                logger.info(f"[INTERACTION] This is a giveaway interaction!")

    def cog_unload(self):
        self.check_giveaways.cancel()
    
    @tasks.loop(seconds=15)
    async def check_giveaways(self):
        """Check for ended giveaways."""
        session = self.db.get_session()
        try:
            # Get active giveaways that have ended
            now = datetime.utcnow()
            ended_giveaways = session.query(Giveaway).filter(
                Giveaway.ended == False,
                Giveaway.end_time <= now
            ).all()
            
            for giveaway in ended_giveaways:
                await self.end_giveaway_actions(giveaway, session)
                
        except Exception as e:
            logger.error(f"Error checking giveaways: {e}")
        finally:
            session.close()

    @check_giveaways.before_loop
    async def before_check_giveaways(self):
        await self.bot.wait_until_ready()

    async def end_giveaway_actions(self, giveaway, session):
        """Perform actions when a giveaway ends."""
        try:
            channel = self.bot.get_channel(giveaway.channel_id)
            if not channel:
                # Channel deleted? Mark ended.
                giveaway.ended = True
                session.commit()
                return

            try:
                message = await channel.fetch_message(giveaway.message_id)
            except discord.NotFound:
                giveaway.ended = True
                session.commit()
                return

            # Determine winners from entrants
            entrants = json.loads(giveaway.entrants) if giveaway.entrants else []
            
            # Fallback for old giveaways (pre-buttons): check reactions
            if not entrants:
                for reaction in message.reactions:
                    if str(reaction.emoji) == "🎉":
                        async for user in reaction.users():
                            if not user.bot:
                                entrants.append(user.id)

            winner_ids = []
            if len(entrants) > 0:
                count = min(len(entrants), giveaway.winner_count)
                winner_ids = random.sample(entrants, count)
                winners_mentions_list = [f"<@{uid}>" for uid in winner_ids]
                winners_text = ", ".join(winners_mentions_list)
                
                embed = message.embeds[0]
                embed.description = f"**Prize:** {giveaway.prize}\n**Winner(s):** {winners_text}\n**Ended:** {discord.utils.format_dt(datetime.utcnow(), style='R')}"
                if giveaway.color:
                    embed.color = discord.Color(int(giveaway.color.lstrip('#'), 16))
                else:
                    embed.color = discord.Color.greyple()
                
                # Disable buttons
                view = discord.ui.View()
                for child in GiveawayView(self.bot).children:
                    child.disabled = True
                    view.add_item(child)

                await message.edit(embed=embed, view=view)
                
                # Send Winner Announcement Embed with Mention
                win_embed = create_success_embed(
                    title="🎉 We have a winner!",
                    description=f"Congratulations to {winners_text} for winning **{giveaway.prize}**!"
                )
                if giveaway.image_url:
                    win_embed.set_thumbnail(url=giveaway.image_url)
                if giveaway.color:
                     win_embed.color = discord.Color(int(giveaway.color.lstrip('#'), 16))
                
                await channel.send(content=f"Congratulations {winners_text}!", embed=win_embed)
            else:
                embed = message.embeds[0]
                embed.description = f"**Prize:** {giveaway.prize}\n**Winner(s):** None (No entries)\n**Ended:** {discord.utils.format_dt(datetime.utcnow(), style='R')}"
                embed.color = discord.Color.greyple()
                
                # Disable buttons
                view = discord.ui.View()
                for child in GiveawayView(self.bot).children:
                    child.disabled = True
                    view.add_item(child)

                await message.edit(embed=embed, view=view)
                await channel.send(embed=create_error_embed(f"Giveaway for **{giveaway.prize}** ended with no entries."))

            # Update DB
            giveaway.ended = True
            giveaway.winners = json.dumps(winner_ids)
            session.commit()
            
        except Exception as e:
            logger.error(f"Error ending giveaway {giveaway.id}: {e}")

    @app_commands.command(name="giveaway", description="Start a new giveaway")
    @app_commands.describe(
        duration="Duration (e.g. 1h, 30m, 1d)",
        prize="The prize to win",
        winners="Number of winners (default 1)",
        channel="Channel to host the giveaway in (default current)",
        image="Optional image URL",
        color="Hex color code (e.g. #ff0000)"
    )
    @is_admin()
    async def giveaway(
        self,
        interaction: discord.Interaction,
        duration: str,
        prize: str,
        winners: int = 1,
        image: str = None,
        channel: discord.TextChannel = None,
        color: str = "#fef08a"
    ):
        """Start a new giveaway."""
        target_channel = channel or interaction.channel
        
        delta = parse_duration(duration)
        if not delta:
            await interaction.response.send_message(
                embed=create_error_embed("Invalid duration format. Use 1h, 30m, 1d, etc."),
                ephemeral=True
            )
            return

        end_time = datetime.utcnow() + delta
        try:
             embed_color = int(color.lstrip('#'), 16)
        except:
             embed_color = Config.EMBED_COLOR

        embed = create_base_embed(
            title="🎉 GIVEAWAY 🎉",
            description=f"**Prize:** {prize}\n**Click the button below to enter!**\n\n**Duration:** {format_duration(delta)}\n**Winners:** {winners}\n**Ends:** {discord.utils.format_dt(end_time, style='R')}",
            color=embed_color
        )
        if image:
            embed.set_image(url=image)
        embed.set_footer(text=f"Hosted by {interaction.user}")
        
        # Send ephemeral confirmation first
        await interaction.response.send_message(f"Starting giveaway in {target_channel.mention}...", ephemeral=True)
        
        view = GiveawayView(self.bot)
        msg = await target_channel.send(embed=embed, view=view)
        
        # Save to DB
        session = self.db.get_session()
        try:
            new_giveaway = Giveaway(
                guild_id=interaction.guild_id,
                channel_id=target_channel.id,
                message_id=msg.id,
                prize=prize,
                winner_count=winners,
                image_url=image,
                color=color,
                end_time=end_time,
                entrants="[]",
                created_by=interaction.user.id
            )
            session.add(new_giveaway)
            session.commit()
        except Exception as e:
            logger.error(f"Failed to save giveaway: {e}")
            await target_channel.send("Error starting giveaway database entry.")
        finally:
            session.close()

    @app_commands.command(name="greroll", description="Reroll a giveaway winner")
    @app_commands.describe(message_id="Message ID of the giveaway")
    @is_admin()
    async def greroll(self, interaction: discord.Interaction, message_id: str):
        """Reroll a giveaway."""
        # Convert message_id to int
        try:
            msg_id = int(message_id)
        except ValueError:
            await interaction.response.send_message("Invalid Message ID", ephemeral=True)
            return

        session = self.db.get_session()
        try:
            giveaway = session.query(Giveaway).filter_by(message_id=msg_id, guild_id=interaction.guild_id).first()
            if not giveaway or not giveaway.ended:
                await interaction.response.send_message("Giveaway not found or not ended yet.", ephemeral=True)
                return
            
            channel = self.bot.get_channel(giveaway.channel_id)
            entrants = json.loads(giveaway.entrants) if giveaway.entrants else []

            # Legacy fallback
            if not entrants:
                try:
                    msg = await channel.fetch_message(msg_id)
                    for reaction in msg.reactions:
                        if str(reaction.emoji) == "🎉":
                            async for user in reaction.users():
                                if not user.bot:
                                    entrants.append(user.id)
                except:
                    pass
            
            if not entrants:
                 await interaction.response.send_message("No entries to reroll.", ephemeral=True)
                 return
            
            new_winner_id = random.choice(entrants)
            await channel.send(f"🎉 **Reroll!** The new winner is <@{new_winner_id}>! Congratulations!")
            await interaction.response.send_message("Rerolled!", ephemeral=True)
            
        finally:
             session.close()

    @app_commands.command(name="gend", description="End a giveaway immediately")
    @app_commands.describe(message_id="Message ID of the giveaway")
    @is_admin()
    async def gend(self, interaction: discord.Interaction, message_id: str):
        """End a giveaway manually."""
        try:
            msg_id = int(message_id)
        except ValueError:
             await interaction.response.send_message("Invalid Message ID", ephemeral=True)
             return

        session = self.db.get_session()
        try:
            giveaway = session.query(Giveaway).filter_by(message_id=msg_id, guild_id=interaction.guild_id).first()
            if not giveaway:
                await interaction.response.send_message("Giveaway not found.", ephemeral=True)
                return
            
            if giveaway.ended:
                await interaction.response.send_message("Giveaway already ended.", ephemeral=True)
                return

            # Force end time to now to trigger logic or call helper
            giveaway.end_time = datetime.utcnow()
            await self.end_giveaway_actions(giveaway, session)
            await interaction.response.send_message("Giveaway ended.", ephemeral=True)
            
        finally:
            session.close()

async def setup(bot):
    await bot.add_cog(Giveaways(bot))
