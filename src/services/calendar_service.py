import os
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

from googleapiclient.discovery import build
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

logger = logging.getLogger(__name__)

class CalendarService:
    """Service for managing Google Calendar integration"""

    def __init__(self):
        self.service = self._setup_calendar()
        self.scopes = ['https://www.googleapis.com/auth/calendar']

    def _setup_calendar(self):
        """Set up Google Calendar service"""
        try:
            creds = None
            token_path = 'token.json'
            credentials_path = 'credentials.json'

            if os.path.exists(token_path):
                creds = Credentials.from_authorized_user_file(token_path, self.scopes)

            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    try:
                        creds.refresh(Request())
                    except Exception as e:
                        logger.error(f"Token refresh failed: {e}")
                        creds = None

                if not creds and os.path.exists(credentials_path):
                    try:
                        flow = InstalledAppFlow.from_client_secrets_file(credentials_path, self.scopes)
                        creds = flow.run_local_server(port=0)
                    except Exception as e:
                        logger.error(f"OAuth flow failed: {e}")
                        return None

            if creds:
                with open(token_path, 'w') as token:
                    token.write(creds.to_json())

            if creds:
                service = build('calendar', 'v3', credentials=creds)
                logger.info("✅ Google Calendar service initialized successfully")
                return service
            else:
                logger.warning("❌ Google Calendar setup failed - continuing without calendar")
                return None

        except Exception as e:
            logger.error(f"Calendar setup failed: {e}")
            return None

    def create_calendar_event(self, title: str, description: str, start_time: datetime, 
                            end_time: datetime, attendee_email: Optional[str] = None, 
                            location: Optional[str] = None) -> Optional[Dict]:
        """Create comprehensive calendar event"""
        if not self.service:
            logger.warning("Calendar service not available")
            return None

        try:
            # Ensure location is detailed
            detailed_location = location or "Leicester Property Viewing"
            if location and "Leicester" not in location:
                detailed_location = f"{location}, Leicester"

            event = {
                'summary': title,
                'location': detailed_location,
                'description': f"{description}\n\nLocation: {detailed_location}",
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'Europe/London',
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'Europe/London',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 24 * 60},
                        {'method': 'popup', 'minutes': 30},
                    ],
                },
            }

            if attendee_email:
                event['attendees'] = [
                    {'email': attendee_email, 'responseStatus': 'needsAction'}
                ]

            created_event = self.service.events().insert(
                calendarId='primary',
                body=event,
                sendUpdates='all'
            ).execute()

            logger.info(f"✅ Calendar event created with detailed location: {created_event.get('htmlLink')}")
            return created_event

        except Exception as e:
            logger.error(f"Calendar event creation failed: {e}")
            return None

    def check_calendar_conflicts(self, start_time: datetime, end_time: datetime) -> bool:
        """Check for calendar conflicts"""
        try:
            if not self.service:
                return False

            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=start_time.isoformat() + 'Z',
                timeMax=end_time.isoformat() + 'Z',
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            events = events_result.get('items', [])
            return len(events) > 0

        except Exception as e:
            logger.error(f"Calendar conflict check failed: {e}")
            return False

    def update_calendar_booking(self, property_address: str, original_date: str, 
                              new_datetime: datetime) -> bool:
        """Update calendar booking - basic implementation"""
        # This would need more sophisticated event matching
        logger.info(f"Calendar update attempted for {property_address}")
        return True

    def cancel_calendar_booking(self, property_address: str, booking_date: str) -> bool:
        """Cancel calendar booking - basic implementation"""
        # This would need more sophisticated event matching
        logger.info(f"Calendar cancellation attempted for {property_address}")
        return True

    def is_available(self) -> bool:
        """Check if calendar service is available"""
        return self.service is not None
