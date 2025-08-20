# Property Manager's Assistant Bot

A sophisticated AI-powered Telegram bot for property lettings in UK. This bot provides comprehensive property search, tenant qualification, and booking management with integrated email notifications and calendar scheduling.

## Features

### 🏠 Property Management
- **AI-Powered Property Search**: Semantic search using Weaviate vector database
- **Comprehensive Tenant Qualification**: Automated screening based on income, employment, and legal requirements
- **Smart Location Mapping**: Enhanced Leicester area recognition and mapping
- **Advanced Filtering**: Parking, garden, pet-friendly, furnished/unfurnished preferences

### 📅 Booking System
- **Instant Viewing Bookings**: Automated scheduling with email confirmations
- **Google Calendar Integration**: Automatic calendar event creation
- **Booking Management**: Update and cancel bookings with notifications
- **Comprehensive Email Notifications**: Detailed emails to both clients and company

### 🤖 AI Integration
- **OpenAI GPT Integration**: Natural language processing for user interactions
- **LLM-Native Architecture**: Intelligent conversation flow and information extraction
- **Tool-Based Functionality**: Structured function calling for precise operations

### 📧 Communication
- **Professional Email Templates**: Branded email communications
- **SMTP Integration**: Reliable email delivery
- **Multi-stage Notifications**: Booking confirmations, updates, and cancellations

## Project Structure

```
Property Manager-bot/
├── main.py                          # Application entry point
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment variables template
├── .gitignore                       # Git ignore rules
├── README.md                        # Project documentation
├── config/
│   ├── __init__.py
│   └── settings.py                  # Configuration and settings
├── src/
│   ├── __init__.py
│   ├── bot/
│   │   ├── __init__.py
│   │   ├── telegram_bot.py          # Main bot class
│   │   └── handlers/
│   │       ├── __init__.py
│   │       ├── commands.py          # Command handlers (/start, /help, etc.)
│   │       └── messages.py          # Message processing and LLM integration
│   ├── services/
│   │   ├── __init__.py
│   │   ├── weaviate_service.py      # Vector database operations
│   │   ├── email_service.py         # Email functionality
│   │   ├── calendar_service.py      # Google Calendar integration
│   │   └── llm_service.py           # OpenAI LLM interactions
│   ├── models/
│   │   ├── __init__.py
│   │   └── session.py               # User session management
│   └── utils/
│       ├── __init__.py
│       ├── datetime_parser.py       # Date/time parsing utilities
│       └── formatters.py            # Data formatting utilities
```

## Installation

### Prerequisites
- Python 3.8 or higher
- Telegram Bot Token (from @BotFather)
- OpenAI API Key
- Weaviate Cloud Service instance
- Gmail account with App Password (for email notifications)
- Google Calendar API credentials (optional)

### Setup

1. **Clone the repository:**
   ```bash
   git clone <your-repository-url>
   cd <repository folder>
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` file with your actual credentials:
   ```env
   TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
   OPENAI_API_KEY=your_openai_api_key_here
   OPENAI_MODEL=gpt-4-turbo
   WCS_URL=your_weaviate_cluster_url_here
   WCS_API_KEY=your_weaviate_api_key_here
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   EMAIL_USER=your_email@gmail.com(email of the property manager)
   EMAIL_PASSWORD=your_app_password_here
   COMPANY_EMAIL=lettings@xyz.co.uk
   ```

5. **Optional: Google Calendar Setup**
   - Create a Google Cloud Project
   - Enable Google Calendar API
   - Download `credentials.json` and place in project root
   - First run will prompt for OAuth authorization

## Usage

### Running the Bot

```bash
python main.py
```

### Bot Commands

- `/start` - Initialize the bot and begin property search
- `/reset` - Clear all user data and start fresh
- `/help` - Display comprehensive help information

### Conversation Flow

1. **Welcome & Introduction**: Bot greets user and explains services
2. **Information Collection**: Gathers requirements (budget, bedrooms, location, etc.)
3. **Qualification Process**: Validates employment, income, and legal requirements
4. **Property Search**: AI-powered search with personalized results
5. **Booking Management**: Schedule, update, or cancel property viewings

### Qualification Criteria

The bot applies comprehensive screening criteria:
- **Minimum Income**: 3x annual rent
- **Employment**: Permanent contracts required (minimum 6 months)
- **Right to Rent**: UK citizenship, EU settled status, or valid visa
- **Occupancy Limits**: Based on bedroom count and safety regulations
- **Self-Employed**: Minimum 1 year of tax returns required

## Development

### Code Structure

The application follows a modular architecture:

- **Services Layer**: External integrations (Weaviate, OpenAI, Email, Calendar)
- **Handlers Layer**: Telegram bot message and command processing
- **Models Layer**: Data structures and session management
- **Utils Layer**: Utility functions and helpers
- **Config Layer**: Settings and configuration management

### Key Components

1. **SessionManager**: Manages user conversation state and data
2. **WeaviateService**: Handles property search and vector operations
3. **LLMService**: Processes natural language with OpenAI
4. **EmailService**: Sends professional notifications
5. **CalendarService**: Manages viewing appointments

### Adding New Features

1. Add service methods in appropriate service class
2. Update handlers to use new functionality
3. Add tool definitions for LLM integration
4. Update configuration if needed

## Deployment

### Production Checklist

- [ ] Set production environment variables
- [ ] Configure proper logging
- [ ] Set up monitoring and health checks
- [ ] Configure backup for user sessions
- [ ] Test email delivery in production environment
- [ ] Verify Weaviate connection and data
- [ ] Test all qualification scenarios

### Monitoring

Monitor these key metrics:
- Bot response times
- Qualification success rates
- Property search performance
- Email delivery success
- Calendar integration functionality

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with proper testing
4. Submit pull request with detailed description


## Support

For technical support or questions:
- Create an issue in the repository

---

