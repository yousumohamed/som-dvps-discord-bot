import asyncio
import logging
import uvicorn
from bot.main import ModBot
from dashboard.main import app
from bot.config import Config
import os
import sys

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("runner")

async def run_dashboard():
    """Run the dashboard server."""
    # Railway provides PORT environment variable
    port = int(os.getenv("PORT", 8000))
    logger.info(f"Starting dashboard on port {port}")
    config = uvicorn.Config(app, host="0.0.0.0", port=port, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()

async def main():
    """Run both bot and dashboard."""
    # Ensure database tables are created
    from bot.database import db
    try:
        db.create_tables()
        logger.info("Database tables created.")
    except Exception as e:
        logger.error(f"Database error: {e}")

    # Start dashboard in background
    dashboard_task = asyncio.create_task(run_dashboard())
    
    # Start bot
    bot = ModBot()
    try:
        async with bot:
            if not Config.DISCORD_TOKEN:
                 logger.error("DISCORD_TOKEN is missing!")
                 return
            await bot.start(Config.DISCORD_TOKEN)
    except Exception as e:
        logger.error(f"Bot execution error: {e}")
    finally:
        # Cancel dashboard if bot stops
        dashboard_task.cancel()
        try:
            await dashboard_task
        except asyncio.CancelledError:
            pass

if __name__ == "__main__":
    try:
        # Check requirements
        if not Config.DISCORD_TOKEN:
            logger.error("CRITICAL: DISCORD_TOKEN is not set. Please set it in Railway variables.")
            sys.exit(1)
            
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Stopping...")
    except Exception as e:
        logger.error(f"Fatal startup error: {e}")
