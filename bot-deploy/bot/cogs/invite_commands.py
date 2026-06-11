"""Slash commands for invite tracking."""

import discord
from discord import app_commands
from discord.ext import commands

from services.invite_service import invite_service


class InviteCommands(commands.Cog):
    """Invite tracking slash commands."""

    invite = app_commands.Group(
        name="invite",
        description="Invite tracking configuration",
        default_permissions=discord.Permissions(administrator=True),
    )

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.service = invite_service

    @invite.command(name="setchannel", description="Set the invite log channel")
    @app_commands.describe(
        channel="Channel where invite join logs should be sent",
        current="Set the current channel as the invite log channel",
    )
    @app_commands.default_permissions(administrator=True)
    async def setchannel(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel | None = None,
        current: bool = False,
    ):
        if not interaction.guild or not isinstance(interaction.channel, discord.TextChannel):
            await interaction.response.send_message("This command can only be used in a server text channel.", ephemeral=True)
            return

        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("Only administrators can use this command.", ephemeral=True)
            return

        target_channel = interaction.channel if current else channel
        if target_channel is None:
            await interaction.response.send_message(
                "Choose a channel or set `current` to true.",
                ephemeral=True,
            )
            return

        await self.service.set_invite_channel(interaction.guild.id, target_channel.id)
        await interaction.response.send_message(
            f"Invite log channel set to {target_channel.mention}.",
            ephemeral=True,
        )

    @app_commands.command(name="invite-summary", description="Show ranked invite totals")
    async def invite_summary(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("This command can only be used in a server.", ephemeral=True)
            return

        await interaction.response.defer()
        rows = await self.service.get_invite_summary(interaction.guild.id)
        if not rows:
            await interaction.followup.send("No invite statistics have been recorded yet.")
            return

        lines = []
        for index, row in enumerate(rows, start=1):
            lines.append(f"#{index} <@{row.inviter_id}> - {row.total_invites} invites")

        await interaction.followup.send("\n".join(lines[:50]))


async def setup(bot):
    await bot.add_cog(InviteCommands(bot))
