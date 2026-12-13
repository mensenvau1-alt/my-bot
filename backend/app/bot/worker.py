"""Run the bot with long polling instead of a webhook.

Usage: python -m app.bot.worker
"""
import asyncio

from app.core.logging import setup_logging
from app.bot.runner import start_polling

if __name__ == "__main__":
    setup_logging()
    asyncio.run(start_polling())
