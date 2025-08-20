import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Logging configuration
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)

class Config:
    """Configuration class for the Tranquility Homes Bot"""

    # Bot Configuration
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4-turbo')

    # Weaviate Configuration
    WCS_URL = os.getenv("WCS_URL")
    WCS_API_KEY = os.getenv("WCS_API_KEY")

    # Email Configuration
    SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    EMAIL_USER = os.getenv('EMAIL_USER')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
    COMPANY_EMAIL = os.getenv('COMPANY_EMAIL', 'lettings@tranquilityhomes.co.uk')

    # Validation
    @classmethod
    def validate_required_env_vars(cls):
        """Validate that all required environment variables are set"""
        required_vars = [
            'TELEGRAM_BOT_TOKEN', 
            'OPENAI_API_KEY', 
            'WCS_URL', 
            'WCS_API_KEY'
        ]
        missing_vars = [var for var in required_vars if not getattr(cls, var)]

        if missing_vars:
            logger.error(f"❌ Missing environment variables: {missing_vars}")
            raise ValueError(f"Missing required environment variables: {missing_vars}")

        logger.info("✅ Environment variables validated")
        return True

# Screening criteria configuration
SCREENING_CRITERIA = {
    'min_income_multiplier': 3,
    'employment_types_approved': [
        'permanent', 'full-time', 'salary-based', 'contract', 'self-employed',
        'cleaner', 'hospital', 'nhs', 'analyst', 'finance', 'teacher', 'nurse',
        'engineer', 'manager', 'supervisor', 'administrator', 'consultant',
        'developer', 'specialist', 'coordinator', 'officer'
    ],
    'employment_types_rejected': [
        'temporary', 'zero-hours', 'casual', 'agency', 'temp', 'seasonal',
        'freelance-temporary', 'gig-work', 'on-call'
    ],
    'min_employment_duration_months': 6,
    'self_employed_min_tax_years': 1,
    'right_to_rent_required': True,
    'max_occupancy_rules': {1: 2, 2: 4, 3: 6, 4: 8, 5: 10},
    'deposit_amount': '6 weeks rent',
    'advance_rent': '1 month',
    'min_tenancy_period': '12 months',
    'credit_check_required': True,
    'references_required': True
}

# Professional responses
PROFESSIONAL_RESPONSES = {
    'welcome': "Thank you for your inquiry about our property. I'm delighted to help you find a suitable home in Leicester.",
    'qualification_start': "Would you be happy to answer a few quick questions to ensure this property suits your needs perfectly?",
    'income_approved': "Brilliant! That meets our requirements perfectly.",
    'property_match': "Lovely! I can see you'd be an excellent fit for this property.",
    'booking_success': "Excellent! I've arranged your viewing. You'll receive a calendar invitation shortly with the property address and my contact details.",
    # Polite Rejections with detailed explanations
    'income_rejection': "Thank you for your interest. Unfortunately, our properties require a gross annual income of at least 3 times the annual rent. For this £{rent}/month property, we need £{required_income:,} annual income.",
    'employment_rejection': "Thank you for the information. For our properties, we require permanent employment contracts rather than temporary positions. This helps ensure tenancy stability. Best of luck with your search!",
    'occupancy_rejection': "I appreciate your inquiry, but this property has a maximum occupancy of {max_occupants} people for safety and comfort reasons. I'd be happy to show you properties suitable for {requested_occupants} occupants.",
    'right_to_rent_rejection': "I appreciate your inquiry, but we require confirmation of right to rent status before proceeding with viewings, as required by UK law.",
    'employment_duration_rejection': "Thank you for your interest. We require applicants to have been in their current role for at least 6 months for tenancy stability.",
    'credit_check_notice': "Please note that a successful application will be subject to credit checks and landlord references.",
    'deposit_notice': "The deposit for this property would be 6 weeks' rent, payable upon successful application."
}

# Conversation states
STATES = {
    'INITIAL': 'initial',
    'COLLECTING_INFO': 'collecting_info',
    'QUALIFIED': 'qualified',
    'SEARCHING': 'searching',
    'BOOKING': 'booking',
    'COMPLETED': 'completed'
}
