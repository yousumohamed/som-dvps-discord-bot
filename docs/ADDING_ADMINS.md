# How to Add Dashboard Admins

This guide explains how to grant other Discord users access to the **Admin Dashboard** and **Custom Commands** management.

There are currently two ways a user can gain admin access:

## Method 1: The Bot Owner
The user specified in the `.env` file automatically gets admin access.
1. Open your `.env` file.
2. Find the `OWNER_ID` variable.
3. Set it to your Discord User ID.
   ```env
   OWNER_ID="1251488252733558870"
   ```

## Method 2: Adding to `config.py` (For Additional Admins)
If you need to give multiple users admin access, you can add their Discord IDs directly to the bot's configuration file.

1. Open the file `bot/config.py`.
2. Scroll to around Line 48 to find the `ADMIN_IDS` section.
3. You will see a set like this:
   ```python
   # List of user IDs that have admin access to the dashboard
   ADMIN_IDS = {"1277939197461925961", "1201450011012104226"}
   ```
4. To add a new user, simply add a comma and append their Discord ID (must be wrapped in quotation marks `""`) to the list:
   ```python
   # Example: Adding a new user with ID 123456789012345678
   ADMIN_IDS = {"1277939197461925961", "1201450011012104226", "123456789012345678"}
   ```
5. Save the file and restart your bot/dashboard application.

---

### How to Find a Discord User ID

If you need to find someone's Discord User ID to make them an admin:
1. Go to **Discord Settings** (the gear icon on bottom left).
2. Go to **Advanced** and turn on **Developer Mode**.
3. Right-click on the user's name or profile inside a server or direct message.
4. Click **Copy User ID** at the very bottom of the menu.
5. Paste this number as an admin ID in the config file.
