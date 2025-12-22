import asyncio
import logging
import uvicorn
import os
import sys

# Add current directory to path
sys.path.insert(0, os.getcwd())

from bot.main import ModBot
from dashboard.main import app
from bot.config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("runner")

class BotWithDashboard(ModBot):
    """Custom Bot class that runs the web dashboard alongside the bot."""
    
    async def setup_hook(self):
        # Call the original setup_hook to load cogs/DB
        await super().setup_hook()
        
        # Start the dashboard as a background task
        # We use asyncio.create_task to run it concurrently
        self.dashboard_task = self.loop.create_task(self.start_dashboard())
        logger.info("Dashboard task created")

    async def start_dashboard(self):
        """Run the Uvicorn server."""
        try:
            port = int(os.getenv("PORT", 8000))
            logger.info(f"Starting dashboard on port {port}")
            
            # Configure Uvicorn
            config = uvicorn.Config(
                app, 
                host="0.0.0.0", 
                port=port, 
                log_level="info",
                loop="asyncio"
            )
            server = uvicorn.Server(config)
            
            # Run server
            await server.serve()
        except Exception as e:
            logger.error(f"Dashboard failed to start: {e}")

if __name__ == "__main__":
    try:
        if not Config.DISCORD_TOKEN:
            logger.error("CRITICAL: DISCORD_TOKEN is not set.")
            sys.exit(1)
            
        logger.info("Starting Bot + Dashboard...")
        bot = BotWithDashboard()
        bot.run(Config.DISCORD_TOKEN)
        
    except KeyboardInterrupt:
        pass
    except Exception as e:
        logger.error(f"Fatal error: {e}")
