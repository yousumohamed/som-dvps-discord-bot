import discord
from discord.ext import commands
import logging

logger = logging.getLogger(__name__)

class ReactionRoles(commands.Cog):
    """
    Manages Button-based Reaction Roles.
    Listens for interactions with custom_id starting with 'rr:'.
    """
    
    def __init__(self, bot):
        self.bot = bot
    
    @commands.Cog.listener()
    async def on_interaction(self, interaction: discord.Interaction):
        """Handle button interactions."""
        if interaction.type != discord.InteractionType.component:
            return
            
        custom_id = interaction.data.get("custom_id", "")
        if not custom_id.startswith("rr:"):
            return
            
        # Parse role ID
        try:
            role_id = int(custom_id.split(":")[1])
        except (IndexError, ValueError):
            await interaction.response.send_message("Invalid role configuration.", ephemeral=True)
            return
            
        guild = interaction.guild
        if not guild:
            return

        role = guild.get_role(role_id)
        if not role:
            await interaction.response.send_message("❌ Role not found. It may have been deleted.", ephemeral=True)
            return

        # Toggle Role
        user = interaction.user
        try:
            if role in user.roles:
                await user.remove_roles(role)
                await interaction.response.send_message(f"❌ Removed **{role.name}**", ephemeral=True)
            else:
                await user.add_roles(role)
                await interaction.response.send_message(f"✅ Added **{role.name}**", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ I don't have permission to manage this role. Please check my hierarchy.", ephemeral=True)
        except Exception as e:
            logger.error(f"Error toggling role: {e}")
            await interaction.response.send_message("❌ An error occurred.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(ReactionRoles(bot))
