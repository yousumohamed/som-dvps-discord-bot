"""
Run this script to add missing columns to your Railway database.
This connects to your Railway PostgreSQL database and adds the required columns.
"""

from bot.database import db
from sqlalchemy import text

def run_migration():
    print("Starting database migration...")
    session = db.get_session()
    
    try:
        # Add image_url to giveaways
        print("Adding image_url column to giveaways table...")
        try:
            session.execute(text("ALTER TABLE giveaways ADD COLUMN image_url TEXT"))
            session.commit()
            print("[OK] Added image_url column to giveaways table")
        except Exception as e:
            if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                print("[OK] image_url column already exists")
                session.rollback()
            else:
                print(f"[WARNING] Error adding image_url: {e}")
                session.rollback()
        
        # Add auto_bot_role_id to guild_settings
        print("Adding auto_bot_role_id column to guild_settings table...")
        try:
            session.execute(text("ALTER TABLE guild_settings ADD COLUMN auto_bot_role_id BIGINT"))
            session.commit()
            print("[OK] Added auto_bot_role_id column to guild_settings table")
        except Exception as e:
            if "already exists" in str(e).lower() or "duplicate" in str(e).lower():
                print("[OK] auto_bot_role_id column already exists")
                session.rollback()
            else:
                print(f"[WARNING] Error adding auto_bot_role_id: {e}")
                session.rollback()
        
        print("\n[SUCCESS] Migration completed successfully!")
        print("You can now push your code to Railway.")
        
    except Exception as e:
        print(f"\n[ERROR] Migration failed: {e}")
        session.rollback()
    finally:
        session.close()

if __name__ == "__main__":
    run_migration()

