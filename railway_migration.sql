-- Run this SQL directly in Railway's PostgreSQL database
-- Go to Railway > Postgres > Data tab > Query

-- Add image_url column to giveaways table
ALTER TABLE giveaways ADD COLUMN image_url TEXT;

-- Add auto_bot_role_id column to guild_settings table
ALTER TABLE guild_settings ADD COLUMN auto_bot_role_id BIGINT;
