"""
Announcements cog for sending announcements.
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
from typing import Optional

from bot.utils.checks import is_admin
from bot.utils.embeds import create_base_embed
from bot.database import Announcement
from bot.config import Config

logger = logging.getLogger(__name__)


class AnnouncementModal(discord.ui.Modal, title="Create Announcement"):
    title_input = discord.ui.TextInput(
        label="Title",
        placeholder="Announcement Title",
        required=True,
        max_length=256
    )
    
    content_input = discord.ui.TextInput(
        label="Content",
        style=discord.TextStyle.paragraph,
        placeholder="Markdown supported content...",
        required=True,
        max_length=4000
    )
    
    image_url_input = discord.ui.TextInput(
        label="Image URL (Optional)",
        placeholder="https://...",
        required=False
    )
    
    footer_input = discord.ui.TextInput(
        label="Footer Text (Optional)",
        placeholder="e.g. Sent by Admin",
        required=False,
        max_length=100
    )

    def __init__(self, bot, channel):
        super().__init__()
        self.bot = bot
        self.channel = channel

    async def on_submit(self, interaction: discord.Interaction):
        # Create Embed
        embed = discord.Embed(
            title=self.title_input.value,
            description=self.content_input.value,
            color=Config.EMBED_COLOR
        )
        
        if self.image_url_input.value:
            embed.set_image(url=self.image_url_input.value)
            
        footer_text = self.footer_input.value or f"Posted by {interaction.user.display_name}"
        embed.set_footer(text=footer_text, icon_url=interaction.guild.icon.url if interaction.guild.icon else None)
        embed.timestamp = discord.utils.utcnow()

        # Send to channel
        try:
            msg = await self.channel.send(embed=embed)
            
            # Save to DB
            session = self.bot.db.get_session()
            try:
                new_announcement = Announcement(
                    guild_id=interaction.guild_id,
                    channel_id=self.channel.id,
                    title=self.title_input.value,
                    description=self.content_input.value,
                    image_url=self.image_url_input.value,
                    footer_text=footer_text,
                    sent_by=interaction.user.id
                )
                session.add(new_announcement)
                session.commit()
            finally:
                session.close()

            await interaction.response.send_message(f"Announcement sent to {self.channel.mention}!", ephemeral=True)
            
        except discord.Forbidden:
             await interaction.response.send_message(f"Error: I don't have permission to send messages in {self.channel.mention}.", ephemeral=True)
        except Exception as e:
             await interaction.response.send_message(f"Error sending announcement: {e}", ephemeral=True)


class Announcements(commands.Cog):
    """Announcement commands."""
    
    def __init__(self, bot):
        self.bot = bot
        
    @app_commands.command(name="announce", description="Create and send an announcement")
    @app_commands.describe(channel="Channel to send the announcement to")
    @is_admin()
    async def announce(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel
    ):
        """Create a new announcement."""
        # Check perms first
        if not channel.permissions_for(interaction.guild.me).send_messages:
            await interaction.response.send_message(f"I cannot send messages in {channel.mention}.", ephemeral=True)
            return
            
        await interaction.response.send_modal(AnnouncementModal(self.bot, channel))

async def setup(bot):
    await bot.add_cog(Announcements(bot))
