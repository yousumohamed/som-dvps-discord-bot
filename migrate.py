from bot.database import db, Base
from sqlalchemy import text
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate():
    session = db.get_session()
    try:
        # Check if giveaways table exists
        logger.info("Checking database schema...")
        
        # 1. Add image_url to giveaways
        try:
            session.execute(text("ALTER TABLE giveaways ADD COLUMN image_url TEXT"))
            logger.info("Added image_url column to giveaways table.")
        except Exception as e:
            if "duplicate column" in str(e).lower() or "no such table" in str(e).lower():
                logger.info("Column image_url already exists or table missing.")
            else:
                logger.warning(f"Note regarding giveaways migration: {e}")
                
        # 2. Create new tables (ButtonRole)
        # SQLAlchemy create_all only creates tables that don't exist
        db.create_tables()
        logger.info("Created new tables if missing.")
        
        session.commit()
        logger.info("Migration complete.")
        
    except Exception as e:
        logger.error(f"Migration failed: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    migrate()
