"""
Auto-moderation cog for spam and link protection.
"""

import discord
from discord.ext import commands
import logging
from datetime import datetime, timedelta
import collections

from bot.utils.helpers import is_url
from bot.utils.embeds import create_base_embed

logger = logging.getLogger(__name__)


class AutoMod(commands.Cog):
    """Auto-moderation system."""
    
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db
        # Store message timestamps for spam detection: {user_id: [timestamp, ...]}
        self.spam_cache = collections.defaultdict(lambda: collections.deque(maxlen=5))
        # Store last message content for duplicate detection: {user_id: content}
        self.last_message = {}
    
    def is_immune(self, member: discord.Member) -> bool:
        """Check if member is immune to auto-mod."""
        if member.bot:
            return True
        
        # Admins and Mods are immune
        if (member.guild_permissions.administrator or 
            member.guild_permissions.manage_messages or 
            member.guild_permissions.ban_members or
            member.guild_permissions.kick_members):
            return True
            
        return False
    
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """Monitor messages for spam and links."""
        if not message.guild or message.author.bot:
            return
            
        # Skip if immune
        if self.is_immune(message.author):
            return
            
        settings = self.db.get_guild_settings(message.guild.id)
        
        # Check Anti-Link
        if settings.anti_link_enabled:
            if await self.check_anti_link(message):
                return
        
        # Check Anti-Spam
        if settings.anti_spam_enabled:
            if await self.check_anti_spam(message):
                return
    
    async def check_anti_link(self, message: discord.Message) -> bool:
        """Check for unauthorized links."""
        if is_url(message.content):
            try:
                await message.delete()
                
                embed = create_base_embed(
                    title="⚠️ Link Removed",
                    description=f"{message.author.mention}, links are not allowed in this server.",
                    color=discord.Color.red()
                )
                
                msg = await message.channel.send(embed=embed)
                # Delete checking message after 5 seconds
                await msg.delete(delay=5)
                
                # Log action
                self.db.log_moderation_action(
                    guild_id=message.guild.id,
                    user_id=message.author.id,
                    moderator_id=self.bot.user.id,
                    action_type="warn",
                    reason="Posted a link (Auto-Mod)"
                )
                
                return True
            except discord.Forbidden:
                pass
            except Exception as e:
                logger.error(f"Anti-link error: {e}")
                
        return False
    
    async def check_anti_spam(self, message: discord.Message) -> bool:
        """Check for spam behavior."""
        user_id = message.author.id
        now = datetime.utcnow()
        
        # 1. Check for max mentions
        if len(message.mentions) > 5:
            await self.handle_spam(message, "Too many mentions")
            return True
        
        # 2. Check for duplicate messages
        if user_id in self.last_message and self.last_message[user_id] == message.content:
            # Check if previous duplicate was very recent (e.g. < 5 seconds)
            # For simplicity, we just check exact content repetition now
            # In a full system, we might need a counter for duplicates
            pass
        self.last_message[user_id] = message.content
        
        # 3. Check for rapid messages (rate limit)
        # Add current timestamp
        self.spam_cache[user_id].append(now)
        
        # If we have 5 messages
        if len(self.spam_cache[user_id]) == 5:
            # Check time difference between first and last of the 5
            time_diff = (self.spam_cache[user_id][-1] - self.spam_cache[user_id][0]).total_seconds()
            
            # If 5 messages in less than 5 seconds -> Spam
            if time_diff < 5:
                # Clear cache to avoid double triggering immediately
                self.spam_cache[user_id].clear()
                await self.handle_spam(message, "Sending messages too fast")
                return True
                
        return False
    
    async def handle_spam(self, message: discord.Message, reason: str):
        """Handle detected spam."""
        try:
            # Delete the spam message
            await message.delete()
            
            # Timeout the user for 1 hour
            duration = timedelta(hours=1)
            await message.author.timeout(duration, reason=f"Auto-Mod found spam: {reason}")
            
            embed = create_base_embed(
                title="🛡️ Spam Detected",
                description=f"{message.author.mention} has been muted for 1 hour.\n**Reason:** {reason}",
                color=discord.Color.red()
            )
            
            await message.channel.send(embed=embed)
            
            # Log action
            self.db.log_moderation_action(
                guild_id=message.guild.id,
                user_id=message.author.id,
                moderator_id=self.bot.user.id,
                action_type="mute",
                reason=f"Spam detected: {reason}",
                duration="1 hour"
            )
            
        except discord.Forbidden:
            logger.warning(f"Missing permissions to handle spam in guild {message.guild.id}")
        except Exception as e:
            logger.error(f"Handle spam error: {e}")


async def setup(bot):
    """Load the cog."""
    await bot.add_cog(AutoMod(bot))
