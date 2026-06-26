import asyncio
import logging
import uvicorn
import os
import sys
import signal
import httpx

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
    
    def __init__(self):
        super().__init__()
        self.dashboard_task = None
        self.server = None
        
    async def setup_hook(self):
        # Call the original setup_hook to load cogs/DB
        await super().setup_hook()
        
        # Start the dashboard as a background task
        self.dashboard_task = self.loop.create_task(self.start_dashboard())
        logger.info("Dashboard task created")

        # Start keep-alive task
        if Config.DASHBOARD_URL:
            self.loop.create_task(self.keep_alive())
            logger.info(f"Keep-alive task started for {Config.DASHBOARD_URL}")

    async def keep_alive(self):
        """Ping the dashboard every 10 minutes to prevent Render sleep."""
        await self.wait_until_ready()
        while not self.is_closed():
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(Config.DASHBOARD_URL)
                    logger.info(f"Keep-alive ping to {Config.DASHBOARD_URL}: {response.status_code}")
            except Exception as e:
                logger.error(f"Keep-alive ping failed: {e}")
            await asyncio.sleep(600)  # 10 minutes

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
            self.server = uvicorn.Server(config)
            
            # Run server
            await self.server.serve()
        except asyncio.CancelledError:
            logger.info("Dashboard task cancelled")
        except Exception as e:
            logger.error(f"Dashboard failed: {e}")
    
    async def close(self):
        """Override close to properly shutdown dashboard."""
        logger.info("Shutting down bot and dashboard...")
        
        # Shutdown dashboard server first
        if self.server:
            self.server.should_exit = True
            
        # Cancel dashboard task
        if self.dashboard_task and not self.dashboard_task.done():
            self.dashboard_task.cancel()
            try:
                await self.dashboard_task
            except asyncio.CancelledError:
                pass
        
        # Call parent close
        await super().close()

if __name__ == "__main__":
    try:
        if not Config.DISCORD_TOKEN:
            logger.error("CRITICAL: DISCORD_TOKEN is not set.")
            sys.exit(1)
            
        logger.info("Starting Bot + Dashboard...")
        bot = BotWithDashboard()
        
        # Run the bot (this blocks until shutdown)
        bot.run(Config.DISCORD_TOKEN, reconnect=True)
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
