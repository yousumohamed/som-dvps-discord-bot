"""
Webhook cog for managing and using webhooks.
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging
import aiohttp

from bot.utils.checks import is_admin, is_command_enabled
from bot.utils.embeds import create_base_embed, create_error_embed, create_success_embed
from bot.database import Webhook as WebhookModel
from bot.config import Config

logger = logging.getLogger(__name__)


class Webhooks(commands.Cog):
    """Webhook management commands."""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
    
    @app_commands.command(name="webhook-create", description="Create a webhook in a channel")
    @app_commands.describe(channel="Channel to create webhook in", name="Name of the webhook")
    @is_admin()
    async def webhook_create(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        name: str
    ):
        """Create a new webhook."""
        try:
            webhook = await channel.create_webhook(name=name, reason=f"Created by {interaction.user}")
            
            session = self.db.get_session()
            try:
                new_wh = WebhookModel(
                    guild_id=interaction.guild_id,
                    name=name,
                    webhook_url=webhook.url
                )
                session.add(new_wh)
                session.commit()
            finally:
                session.close()
                
            await interaction.response.send_message(
                embed=create_success_embed(f"Webhook **{name}** created in {channel.mention}!\nURL sent to your DMs."),
                ephemeral=True
            )
            
            try:
                await interaction.user.send(f"Here is the URL for webhook **{name}** in **{interaction.guild.name}**:\n||{webhook.url}||")
            except discord.Forbidden:
                await interaction.followup.send("Could not DM you the URL. Please ensure DMs are open.", ephemeral=True)
                
        except discord.HTTPException as e:
            await interaction.response.send_message(
                embed=create_error_embed(f"Failed to create webhook: {e}"),
                ephemeral=True
            )

    @app_commands.command(name="say", description="Send a message as a webhook (looks cleaner)")
    @app_commands.describe(message="The message to send", channel="Optional channel")
    @is_command_enabled()
    async def say(
        self,
        interaction: discord.Interaction,
        message: str,
        channel: discord.TextChannel = None
    ):
        """Send a message using a webhook."""
        target_channel = channel or interaction.channel
        
        # Check permissions
        if not target_channel.permissions_for(interaction.guild.me).manage_webhooks:
             await interaction.response.send_message(
                embed=create_error_embed("I need 'Manage Webhooks' permission to do this."),
                ephemeral=True
            )
             return

        # Find or create a valid webhook
        webhooks = await target_channel.webhooks()
        webhook = None
        for wh in webhooks:
            if wh.user == self.bot.user:
                webhook = wh
                break
        
        if not webhook:
            try:
                webhook = await target_channel.create_webhook(name=self.bot.user.name)
            except Exception as e:
                await interaction.response.send_message(
                    embed=create_error_embed(f"Failed to create webhook: {e}"),
                    ephemeral=True
                )
                return
        
        # Send
        await interaction.response.defer(ephemeral=True)
        try:
            await webhook.send(
                content=message,
                username=interaction.guild.me.display_name,
                avatar_url=interaction.guild.me.display_avatar.url
            )
            await interaction.followup.send("Message sent!", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"Failed to send message: {e}", ephemeral=True)
            
    @app_commands.command(name="impersonate", description="Send a message as another user (Admin only)")
    @app_commands.describe(user="User to impersonate", message="Message to say")
    @is_admin()
    async def impersonate(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        message: str
    ):
        """Impersonate a user using webhooks."""
        channel = interaction.channel
        
        webhooks = await channel.webhooks()
        webhook = next((wh for wh in webhooks if wh.user == self.bot.user), None)
        
        if not webhook:
            try:
                webhook = await channel.create_webhook(name="Impersonator")
            except:
                await interaction.response.send_message("Failed to create webhook.", ephemeral=True)
                return

        await interaction.response.defer(ephemeral=True)
        await webhook.send(
            content=message,
            username=user.display_name,
            avatar_url=user.display_avatar.url
        )
        await interaction.followup.send(f"Impersonated {user.mention}", ephemeral=True)

async def setup(bot):
    await bot.add_cog(Webhooks(bot))
