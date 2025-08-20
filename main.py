#!/usr/bin/env python3
"""
Tranquility Homes Leicester Property Bot
Main entry point for the application
"""

import logging
from src.bot.telegram_bot import TelegramPropertyBot

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)

def main():
    """Main execution function"""
    try:
        logger.info("🔥 Initializing Tranquility Homes Leicester Bot")

        # Initialize and run bot
        bot = TelegramPropertyBot()
        logger.info("✅ TelegramPropertyBot initialized successfully")
        logger.info("🚀 Starting bot polling...")

        bot.run()

    except KeyboardInterrupt:
        logger.info("👋 Bot stopped by user")
    except Exception as e:
        logger.error(f"❌ Fatal error in main: {e}", exc_info=True)
        raise

if __name__ == "__main__":
    main()
