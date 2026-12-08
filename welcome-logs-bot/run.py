"""
Runner for the lightweight Welcome & Audit Logs bot + /health server for Render.
"""

import asyncio
import logging
import os
import sys
import discord
import uvicorn
from fastapi import FastAPI

sys.path.insert(0, os.getcwd())

from bot.config import Config
from bot.main import WelcomeLogsBot

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("runner")

app = FastAPI(title="Som DVPS Welcome & Logs Bot", version="1.0.0")


@app.get("/", include_in_schema=False)
@app.head("/", include_in_schema=False)
@app.get("/health", include_in_schema=False)
@app.head("/health", include_in_schema=False)
async def health_check():
    """Health check endpoint for Render and cron-job.org."""
    return {
        "status": "ok",
        "service": "som-dvps-welcome-logs-bot",
        "version": app.version,
    }


async def start_health_server():
    """Start Uvicorn immediately so Render health checks and cron jobs pass."""
    port = int(os.getenv("PORT", 8000))
    logger.info(f"Starting /health server on port {port}")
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
    """Run the Discord bot with exponential backoff on HTTP 429 rate limits."""
    attempt = 0
    while True:
        bot = WelcomeLogsBot()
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
                    f"Retrying in {delay}s..."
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
    logger.info("Starting Welcome & Logs Bot + /health server...")
    await asyncio.gather(
        start_health_server(),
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
