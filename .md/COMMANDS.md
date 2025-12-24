# Commands Reference

Complete reference for all bot commands.

## Table of Contents
- [Moderation Commands](#moderation-commands)
- [Admin Commands](#admin-commands)
- [Utility Commands](#utility-commands)
- [Permission Levels](#permission-levels)

---

## Moderation Commands

All moderation commands require moderator permissions (Kick Members, Ban Members, Manage Messages, or Moderate Members).

### `/ban`
Ban a user from the server.

**Usage:**
```
/ban user:@User [reason:Reason] [delete_messages:0-7]
```

**Parameters:**
- `user` (required): The user to ban
- `reason` (optional): Reason for the ban
- `delete_messages` (optional): Delete messages from last N days (0-7)

**Examples:**
```
/ban user:@Spammer reason:Spamming advertisements
/ban user:@Toxic reason:Harassment delete_messages:1
```

**Notes:**
- Bot must have "Ban Members" permission
- Cannot ban users with higher roles
- Action is logged to moderation log channel

---

### `/kick`
Kick a user from the server.

**Usage:**
```
/kick user:@User [reason:Reason]
```

**Parameters:**
- `user` (required): The user to kick
- `reason` (optional): Reason for the kick

**Examples:**
```
/kick user:@Troublemaker reason:Breaking server rules
```

**Notes:**
- Bot must have "Kick Members" permission
- Cannot kick users with higher roles
- User can rejoin with a new invite

---

### `/mute`
Timeout a user (temporary mute).

**Usage:**
```
/mute user:@User duration:Duration [reason:Reason]
```

**Parameters:**
- `user` (required): The user to mute
- `duration` (required): Duration (e.g., 10m, 1h, 2d, 1w)
- `reason` (optional): Reason for the mute

**Duration Formats:**
- `10s` or `10sec` = 10 seconds
- `5m` or `5min` = 5 minutes
- `2h` or `2hr` = 2 hours
- `1d` or `1day` = 1 day
- `1w` or `1week` = 1 week

**Examples:**
```
/mute user:@Spammer duration:10m reason:Spam
/mute user:@Toxic duration:1d reason:Toxic behavior
```

**Notes:**
- Uses Discord's native timeout feature
- Maximum duration is 28 days
- Bot must have "Moderate Members" permission
- Cannot mute users with higher roles

---

### `/unmute`
Remove timeout from a user.

**Usage:**
```
/unmute user:@User
```

**Parameters:**
- `user` (required): The user to unmute

**Examples:**
```
/unmute user:@User
```

---

### `/warn`
Warn a user for rule violations.

**Usage:**
```
/warn user:@User reason:Reason
```

**Parameters:**
- `user` (required): The user to warn
- `reason` (required): Reason for the warning

**Examples:**
```
/warn user:@User reason:Using inappropriate language
/warn user:@User reason:Off-topic messages in general
```

**Notes:**
- Warnings are stored in database
- User receives a DM with the warning (if DMs are enabled)
- Total warning count is shown
- Action is logged to moderation log channel

---

### `/warnings`
View all warnings for a user.

**Usage:**
```
/warnings user:@User
```

**Parameters:**
- `user` (required): The user to check warnings for

**Examples:**
```
/warnings user:@User
```

**Output:**
- List of all warnings with reasons, dates, and moderators
- Total warning count
- Shows up to 10 most recent warnings

---

### `/clear`
Bulk delete messages.

**Usage:**
```
/clear amount:Number
```

**Parameters:**
- `amount` (required): Number of messages to delete (1-100)

**Examples:**
```
/clear amount:10
/clear amount:50
```

**Notes:**
- Bot must have "Manage Messages" permission
- Cannot delete messages older than 14 days (Discord limitation)
- Command message is also deleted

---

### `/lock`
Lock a channel (prevent members from sending messages).

**Usage:**
```
/lock [channel:#channel]
```

**Parameters:**
- `channel` (optional): Channel to lock (defaults to current channel)

**Examples:**
```
/lock
/lock channel:#general
```

**Notes:**
- Removes "Send Messages" permission from @everyone role
- Bot must have "Manage Channels" permission
- Moderators can still send messages

---

### `/unlock`
Unlock a channel.

**Usage:**
```
/unlock [channel:#channel]
```

**Parameters:**
- `channel` (optional): Channel to unlock (defaults to current channel)

**Examples:**
```
/unlock
/unlock channel:#general
```

---

## Admin Commands

All admin commands require administrator permissions (Administrator or Manage Server).

### `/setup`
Display the setup wizard with all configuration commands.

**Usage:**
```
/setup
```

**Output:**
Shows a guide with all available configuration commands.

---

### `/setlogchannel`
Set the channel for moderation logs.

**Usage:**
```
/setlogchannel channel:#channel
```

**Parameters:**
- `channel` (required): Channel for moderation logs

**Examples:**
```
/setlogchannel channel:#mod-logs
```

**Notes:**
- All moderation actions will be logged here
- Bot must have permission to send messages in this channel

---

### `/setwelcomechannel`
Set the channel for welcome messages.

**Usage:**
```
/setwelcomechannel channel:#channel
```

**Parameters:**
- `channel` (required): Channel for welcome messages

**Examples:**
```
/setwelcomechannel channel:#welcome
```

---

### `/setwelcomemessage`
Set a custom welcome message.

**Usage:**
```
/setwelcomemessage message:Message
```

**Parameters:**
- `message` (required): Custom welcome message

**Placeholders:**
- `{user}` - Mentions the new user
- `{server}` - Server name

**Examples:**
```
/setwelcomemessage message:Welcome {user} to {server}! Please read the rules.
/setwelcomemessage message:Hey {user}! You're member #{count} in {server}!
```

---

### `/setautorole`
Set a role to automatically assign to new members.

**Usage:**
```
/setautorole role:@Role
```

**Parameters:**
- `role` (required): Role to assign to new members

**Examples:**
```
/setautorole role:@Member
```

**Notes:**
- Bot must have "Manage Roles" permission
- Bot's role must be higher than the auto-role

---

### `/togglewelcome`
Enable or disable the welcome system.

**Usage:**
```
/togglewelcome enabled:True/False
```

**Parameters:**
- `enabled` (required): True to enable, False to disable

**Examples:**
```
/togglewelcome enabled:True
/togglewelcome enabled:False
```

---

### `/toggleantispam`
Enable or disable anti-spam protection.

**Usage:**
```
/toggleantispam enabled:True/False
```

**Parameters:**
- `enabled` (required): True to enable, False to disable

**Examples:**
```
/toggleantispam enabled:True
```

**Notes:**
- When enabled, the bot will automatically detect and remove spam
- Repeated offenders may be automatically muted

---

### `/toggleantilink`
Enable or disable anti-link protection.

**Usage:**
```
/toggleantilink enabled:True/False
```

**Parameters:**
- `enabled` (required): True to enable, False to disable

**Examples:**
```
/toggleantilink enabled:True
```

**Notes:**
- When enabled, the bot will automatically remove messages containing links
- Moderators are exempt from this filter

---

### `/settings`
View current server settings.

**Usage:**
```
/settings
```

**Output:**
Displays all current server settings including:
- Log channel
- Welcome channel and status
- Auto-role
- Anti-spam status
- Anti-link status
- Prefix

---

## Utility Commands

Available to all users.

### `/ping`
Check bot latency.

**Usage:**
```
/ping
```

**Output:**
Shows bot latency in milliseconds.

---

### `/help`
Show help menu.

**Usage:**
```
/help [category:Category]
```

**Parameters:**
- `category` (optional): Command category (moderation, admin, utility)

**Examples:**
```
/help
/help category:moderation
/help category:admin
```

---

### `/stats`
View server statistics.

**Usage:**
```
/stats
```

**Output:**
- Total members, humans, and bots
- Channel counts
- Role count
- Emoji count
- Boost level
- Server creation date
- Server owner

---

### `/userinfo`
View information about a user.

**Usage:**
```
/userinfo [user:@User]
```

**Parameters:**
- `user` (optional): User to get info about (defaults to yourself)

**Examples:**
```
/userinfo
/userinfo user:@Someone
```

**Output:**
- Username and ID
- Account creation date
- Server join date
- Roles
- Status
- Top role

---

### `/serverinfo`
View server information.

**Usage:**
```
/serverinfo
```

**Output:**
- Server name and ID
- Owner
- Creation date
- Member counts
- Channel counts
- Boost status
- Features

---

### `/uptime`
Check how long the bot has been online.

**Usage:**
```
/uptime
```

**Output:**
Shows bot uptime in days, hours, minutes, and seconds.

---

## Permission Levels

### User
- Can use utility commands
- No moderation permissions required

**Commands:**
- `/ping`
- `/help`
- `/stats`
- `/userinfo`
- `/serverinfo`
- `/uptime`

### Moderator
- Requires at least one of:
  - Kick Members
  - Ban Members
  - Manage Messages
  - Moderate Members

**Commands:**
- All user commands
- `/ban`
- `/kick`
- `/mute`
- `/unmute`
- `/warn`
- `/warnings`
- `/clear`
- `/lock`
- `/unlock`

### Administrator
- Requires one of:
  - Administrator
  - Manage Server

**Commands:**
- All user and moderator commands
- `/setup`
- `/setlogchannel`
- `/setwelcomechannel`
- `/setwelcomemessage`
- `/setautorole`
- `/togglewelcome`
- `/toggleantispam`
- `/toggleantilink`
- `/settings`

---

## Tips and Best Practices

1. **Set up logging first**: Use `/setlogchannel` to track all moderation actions
2. **Configure welcome system**: Set channel and message before enabling
3. **Test commands**: Try commands in a test channel first
4. **Use reasons**: Always provide reasons for moderation actions
5. **Check permissions**: Ensure bot has necessary permissions
6. **Role hierarchy**: Bot cannot moderate users with higher roles
7. **Dashboard**: Use the web dashboard for easier configuration

---

## Troubleshooting

**Commands not showing:**
- Wait a few minutes for Discord to sync
- Check bot permissions
- Try re-inviting the bot

**Command failed:**
- Check bot permissions
- Verify role hierarchy
- Check command parameters
- View error message for details

**Permission denied:**
- Verify you have required permissions
- Check your role hierarchy
- Contact server administrator

---

For more help, visit the [Setup Guide](SETUP.md) or [Deployment Guide](DEPLOYMENT.md).
