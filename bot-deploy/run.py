import asyncio
import logging
import uvicorn
import os
import sys
import discord
import httpx

# Add current directory to path
sys.path.insert(0, os.getcwd())

from bot.main import ModBot
from dashboard.main import app
from bot.config import Config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("runner")


class BotRunner(ModBot):
    """Custom Bot class with keep-alive support."""

    async def setup_hook(self):
        await super().setup_hook()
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
            await asyncio.sleep(600)


async def start_dashboard():
    """Run the Uvicorn server immediately so Render health checks pass."""
    port = int(os.getenv("PORT", 8000))
    logger.info(f"Starting dashboard on port {port}")
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info",
        loop="asyncio",
    )
    server = uvicorn.Server(config)
    await server.serve()


async def run_bot_with_backoff():
    """Run the Discord bot with exponential backoff on Cloudflare 429 rate limits."""
    attempt = 0
    while True:
        bot = BotRunner()
        try:
            await bot.start(Config.DISCORD_TOKEN, reconnect=True)
            break
        except discord.LoginFailure:
            logger.error("CRITICAL: Invalid DISCORD_TOKEN. Stopping bot.")
            break
        except discord.HTTPException as e:
            if e.status == 429:
                delay = min(900, 60 * (2 ** attempt))
                attempt += 1
                logger.warning(
                    f"Discord/Cloudflare rate limited (HTTP 429, attempt {attempt}). "
                    f"Retrying in {delay}s so the dashboard stays online..."
                )
                await asyncio.sleep(delay)
            else:
                logger.error(f"Discord HTTP error ({e.status}): {e}. Retrying in 30s...")
                await asyncio.sleep(30)
        except asyncio.CancelledError:
            logger.info("Bot task cancelled")
            break
        except Exception as e:
            logger.error(f"Bot error: {e}. Retrying in 30s...", exc_info=True)
            await asyncio.sleep(30)
        finally:
            if not bot.is_closed():
                await bot.close()


async def main():
    logger.info("Starting Bot + Dashboard...")
    await asyncio.gather(
        start_dashboard(),
        run_bot_with_backoff(),
    )


if __name__ == "__main__":
    try:
        if not Config.DISCORD_TOKEN:
            logger.error("CRITICAL: DISCORD_TOKEN is not set.")
            sys.exit(1)

        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
