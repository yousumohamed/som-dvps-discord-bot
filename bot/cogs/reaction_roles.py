"""
Reaction Roles cog.
"""

import discord
from discord import app_commands
from discord.ext import commands
import logging

from bot.utils.checks import is_admin
from bot.utils.embeds import create_success_embed, create_error_embed
from bot.database import ReactionRole
from bot.config import Config

logger = logging.getLogger(__name__)


class ReactionRoles(commands.Cog):
    """Reaction Role commands."""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        
    @app_commands.command(name="rr-add", description="Add a reaction role to a message")
    @app_commands.describe(
        message_id="ID of the message",
        emoji="The emoji to react with",
        role="The role to give"
    )
    @is_admin()
    async def rr_add(
        self,
        interaction: discord.Interaction,
        message_id: str,
        emoji: str,
        role: discord.Role
    ):
        """Add a reaction role."""
        # Validate message ID
        try:
            msg_id = int(message_id)
        except ValueError:
            await interaction.response.send_message("Invalid Message ID.", ephemeral=True)
            return
            
        # Check permissions
        if role >= interaction.guild.me.top_role:
             await interaction.response.send_message("I cannot assign that role (it is higher than or equal to my highest role).", ephemeral=True)
             return

        # Fetch message to verify it exists and react to it
        try:
            full_message = await interaction.channel.fetch_message(msg_id)
        except discord.NotFound:
             await interaction.response.send_message("Message not found in this channel.", ephemeral=True)
             return
        except discord.Forbidden:
             await interaction.response.send_message("I don't have permission to read/react in this channel.", ephemeral=True)
             return

        # Add reaction
        try:
            await full_message.add_reaction(emoji)
        except Exception as e:
            await interaction.response.send_message(f"Failed to add reaction: {e}. Make sure I have permission to use external emojis if applicable.", ephemeral=True)
            return

        # Save to DB
        session = self.db.get_session()
        try:
            # Check duplicates
            existing = session.query(ReactionRole).filter_by(
                message_id=msg_id,
                emoji=emoji
            ).first()
            
            if existing:
                existing.role_id = role.id # Update
            else:
                new_rr = ReactionRole(
                    guild_id=interaction.guild_id,
                    channel_id=interaction.channel_id,
                    message_id=msg_id,
                    emoji=emoji,
                    role_id=role.id
                )
                session.add(new_rr)
            
            session.commit()
            
            await interaction.response.send_message(
                embed=create_success_embed(f"Added reaction role!\nEmoji: {emoji}\nRole: {role.mention}\nMessage: [Jump to message]({full_message.jump_url})"),
                ephemeral=True
            )
            
        except Exception as e:
            logger.error(f"Error adding RR: {e}")
            await interaction.response.send_message("Database error occurred.", ephemeral=True)
        finally:
            session.close()

    @app_commands.command(name="rr-remove", description="Remove a reaction role from a message")
    @app_commands.describe(
        message_id="ID of the message",
        emoji="The emoji to remove"
    )
    @is_admin()
    async def rr_remove(
        self,
        interaction: discord.Interaction,
        message_id: str,
        emoji: str
    ):
        """Remove a reaction role."""
        try:
            msg_id = int(message_id)
        except ValueError:
            await interaction.response.send_message("Invalid Message ID.", ephemeral=True)
            return

        session = self.db.get_session()
        try:
            rr = session.query(ReactionRole).filter_by(
                message_id=msg_id,
                emoji=emoji,
                guild_id=interaction.guild_id
            ).first()
            
            if not rr:
                await interaction.response.send_message("Reaction role config not found.", ephemeral=True)
                return
            
            session.delete(rr)
            session.commit()
            
            # Try to remove reaction from message
            try:
                channel = interaction.guild.get_channel(rr.channel_id)
                if channel:
                    msg = await channel.fetch_message(rr.message_id)
                    await msg.clear_reaction(emoji)
            except:
                pass # Ignore if message deleted or no perms
                
            await interaction.response.send_message("Reaction role removed.", ephemeral=True)
            
        finally:
            session.close()

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        """Handle reaction additions."""
        if payload.member.bot:
            return
            
        session = self.db.get_session()
        try:
            # Need to handle custom emojis vs unicode
            emoji_str = str(payload.emoji)
            
            rr = session.query(ReactionRole).filter_by(
                message_id=payload.message_id,
                emoji=emoji_str
            ).first()
            
            if rr:
                guild = self.bot.get_guild(payload.guild_id)
                if not guild: return
                
                role = guild.get_role(rr.role_id)
                if role:
                    try:
                        await payload.member.add_roles(role, reason="Reaction Role")
                    except discord.Forbidden:
                        logger.warning(f"Missing permissions to add role {role.name} in {guild.name}")
        except Exception as e:
            logger.error(f"Error in on_raw_reaction_add: {e}")
        finally:
            session.close()

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        """Handle reaction removals."""
        session = self.db.get_session()
        try:
            emoji_str = str(payload.emoji)
            
            rr = session.query(ReactionRole).filter_by(
                message_id=payload.message_id,
                emoji=emoji_str
            ).first()
            
            if rr:
                guild = self.bot.get_guild(payload.guild_id)
                if not guild: return
                
                member = guild.get_member(payload.user_id)
                if not member: return # Member left?
                
                role = guild.get_role(rr.role_id)
                if role:
                    try:
                        await member.remove_roles(role, reason="Reaction Role Remove")
                    except discord.Forbidden:
                         logger.warning(f"Missing permissions to remove role {role.name} in {guild.name}")
        except Exception as e:
             logger.error(f"Error in on_raw_reaction_remove: {e}")
        finally:
            session.close()

async def setup(bot):
    await bot.add_cog(ReactionRoles(bot))
