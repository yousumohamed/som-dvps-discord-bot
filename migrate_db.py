
import sys
import os
from sqlalchemy import create_engine, text

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from bot.config import Config

def migrate():
    print("Starting migration...")
    database_url = Config.DATABASE_URL
    
    if database_url.startswith("sqlite"):
        engine = create_engine(database_url, connect_args={"check_same_thread": False})
    else:
        engine = create_engine(database_url)
        
    with engine.connect() as connection:
        print("Migrating...")
        
        # SQLite requires separate ALTER TABLE statements
        alter_stmts = [
            "ALTER TABLE guild_settings ADD COLUMN fivem_config VARCHAR(20) DEFAULT 'cfx_code'",
            "ALTER TABLE guild_settings ADD COLUMN fivem_endpoint VARCHAR(100)",
            "ALTER TABLE guild_settings ADD COLUMN fivem_message_id BIGINT",
            "ALTER TABLE guild_settings ADD COLUMN fivem_channel_id BIGINT",
            "ALTER TABLE guild_settings ADD COLUMN fivem_live_stats_enabled BOOLEAN DEFAULT 0",
            "ALTER TABLE guild_settings ADD COLUMN welcome_embed_color VARCHAR(10) DEFAULT '#fef08a'"
        ]
        
        for stmt in alter_stmts:
            try:
                connection.execute(text(stmt))
                print(f"Executed: {stmt}")
            except Exception as e:
                # Ignore error if column exists 
                print(f"Skipping (likely exists): {e}")
        
        connection.commit()
        
        # Verify
        try:
            result = connection.execute(text("PRAGMA table_info(guild_settings)"))
            columns = [row[1] for row in result]
            print(f"\nCurrent Columns in guild_settings: {columns}")
            
            if 'fivem_config' in columns:
                print("\nSUCCESS: fivem_config exists.")
            else:
                print("\nFAILURE: fivem_config is MISSING.")
        except Exception as e:
            print(f"Verification failed: {e}")
            
        print("Migration finished.")

if __name__ == "__main__":
    migrate()
