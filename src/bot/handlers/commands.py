import logging
from telegram import Update
from telegram.ext import ContextTypes

from ...models.session import SessionManager

logger = logging.getLogger(__name__)

class CommandHandlers:
    """Handlers for bot commands"""

    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Enhanced start command with comprehensive welcome"""
        user_id = update.effective_user.id

        # Reset session for new start
        self.session_manager.reset_session(user_id)

        welcome_message = f"""🏠 **Welcome to UK Property Management** 🏠

Hello {update.effective_user.first_name}! I'm your AI property assistant, here to help you find the perfect rental home in Leicester.

🌟 **What I can help you with:**

✅ Find properties matching your exact requirements

✅ Comprehensive qualification process

✅ Instant viewing bookings with calendar integration

✅ Leicester area expertise and local knowledge

✅ Professional rental guidance throughout

🔍 **How it works:**

1. I'll ask some questions to understand your needs

2. Check you meet our qualification criteria

3. Search our extensive property database

4. Book viewings instantly with email confirmations

📋 **Quick Start:**

Just tell me what you're looking for! For example:

• "I need a 2-bed property around £800/month"

• "Looking for a furnished flat in city centre"

• "Family home with garden in Clarendon Park"

💬 Ready to find your perfect home? Just send me a message describing what you're looking for!

---

* Leicester's Trusted Property Specialists*
"""

        await update.message.reply_text(welcome_message, parse_mode='Markdown')

    async def reset_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Reset user session command"""
        user_id = update.effective_user.id
        self.session_manager.reset_session(user_id)

        await update.message.reply_text(
            "🔄 Your session has been reset! You can start fresh with your property search. "
            "Just tell me what you're looking for and I'll help you find the perfect home in Leicester."
        )

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comprehensive help command"""
        help_text = """🆘 **Property Search - Help Guide**

**🏠 Property Search Commands:**

• Just describe what you want naturally

• "2 bed flat £800 city centre"

• "House with garden in Knighton"

• "Studio apartment for students"

**📋 Information I Need:**

• Budget (monthly rent)

• Number of bedrooms

• Preferred areas in Leicester

• Employment details & income

• Number of occupants

• Move-in timeline

**🔧 Special Commands:**

• /start - Begin fresh property search

• /reset - Clear all your information

• /help - Show this help message

**📍 Leicester Areas I Know:**

• City Centre (LE1) - Shopping, restaurants, transport

• Clarendon Park (LE2) - Trendy, near Victoria Park

• Knighton (LE2) - Residential, good schools

• Belgrave (LE4) - Cultural area, great restaurants

• Highfields (LE2) - Near university

• Oadby & Wigston - Family areas

**💬 Example Conversations:**

"Hi, I'm looking for a 2-bedroom flat around £900 per month in city centre"

"I need a house with parking and garden for a family of 4"

"What areas are good for young professionals?"

**📞 Need Human Help?**

Email: lettings@xyz.co.uk

Just start chatting - I'm here to help! 🎯"""

        await update.message.reply_text(help_text, parse_mode='Markdown')
