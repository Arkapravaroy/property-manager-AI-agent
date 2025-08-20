import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from ..models.session import SessionManager
from ..services.weaviate_service import WeaviateService
from ..services.email_service import EmailService
from ..services.calendar_service import CalendarService
from ..services.llm_service import LLMService
from .handlers.commands import CommandHandlers
from .handlers.messages import MessageHandlers
from config.settings import Config

logger = logging.getLogger(__name__)

class TelegramPropertyBot:
    """Main Telegram Bot class for property management"""

    def __init__(self):
        """Initialize the bot with all services and handlers"""
        # Validate configuration
        Config.validate_required_env_vars()

        # Initialize core services
        self.session_manager = SessionManager()

        # Initialize external services
        self.weaviate_service = WeaviateService(
            wcs_url=Config.WCS_URL,
            wcs_api_key=Config.WCS_API_KEY,
            openai_api_key=Config.OPENAI_API_KEY
        )

        self.email_service = EmailService(
            smtp_server=Config.SMTP_SERVER,
            smtp_port=Config.SMTP_PORT,
            email_user=Config.EMAIL_USER,
            email_password=Config.EMAIL_PASSWORD,
            company_email=Config.COMPANY_EMAIL
        )

        self.calendar_service = CalendarService()

        self.llm_service = LLMService(
            api_key=Config.OPENAI_API_KEY,
            model=Config.OPENAI_MODEL
        )

        # Initialize handlers
        self.command_handlers = CommandHandlers(self.session_manager)
        self.message_handlers = MessageHandlers(
            session_manager=self.session_manager,
            weaviate_service=self.weaviate_service,
            email_service=self.email_service,
            calendar_service=self.calendar_service,
            llm_service=self.llm_service
        )

        logger.info("✅ TelegramPropertyBot initialized successfully")

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE):
        """Comprehensive error handling"""
        logger.error("Exception while handling an update:", exc_info=context.error)

        try:
            if isinstance(update, Update) and update.effective_message:
                await update.effective_message.reply_text(
                    "I apologize, but I encountered an error processing your request. "
                    "Please try again, or contact our office directly for assistance."
                )
        except Exception as e:
            logger.error(f"Failed to send error message: {e}")

    def run(self):
        """Run the bot with comprehensive error handling"""
        try:
            logger.info("🚀 Starting Property Bot")

            application = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()

            # Add command handlers
            application.add_handler(CommandHandler("start", self.command_handlers.start_command))
            application.add_handler(CommandHandler("reset", self.command_handlers.reset_command))
            application.add_handler(CommandHandler("help", self.command_handlers.help_command))

            # Add message handler for LLM native processing
            application.add_handler(MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                self.message_handlers.handle_message_llm_native
            ))

            # Add error handler
            application.add_error_handler(self.error_handler)

            logger.info("✅ All handlers configured successfully")
            logger.info("🔥 Bot starting - LLM Native with Comprehensive Qualification & Booking System")

            # Run the bot
            application.run_polling(
                allowed_updates=Update.ALL_TYPES,
                drop_pending_updates=True
            )

        except Exception as e:
            logger.error(f"❌ Bot startup failed: {e}", exc_info=True)
            raise

    def cleanup_old_sessions(self):
        """Clean up old user sessions (can be called periodically)"""
        cleaned_count = self.session_manager.cleanup_old_sessions(hours=24)
        if cleaned_count > 0:
            logger.info(f"Cleaned up {cleaned_count} old sessions")
