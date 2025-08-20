import re
import logging
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

class DateTimeParser:
    """Utility class for parsing date and time strings"""

    @staticmethod
    def parse_datetime(date_str: str, time_str: str = "14:00") -> Optional[datetime]:
        """Enhanced datetime parsing"""
        try:
            today = datetime.now()
            target_date = None

            # Handle relative dates and weekdays
            date_str_lower = date_str.lower().strip()
            days = {
                'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
                'friday': 4, 'saturday': 5, 'sunday': 6
            }

            if date_str_lower == 'today':
                target_date = today.date()
            elif date_str_lower == 'tomorrow':
                target_date = (today + timedelta(days=1)).date()
            elif date_str_lower in days:
                target_weekday = days[date_str_lower]
                days_ahead = (target_weekday - today.weekday() + 7) % 7
                if days_ahead == 0:
                    days_ahead = 7
                target_date = (today + timedelta(days=days_ahead)).date()

            if target_date is None:
                # Handle formats like "19th august", "2025-08-21"
                cleaned_date_str = re.sub(r'(\d+)(st|nd|rd|th)', r'\1', date_str_lower)
                formats_to_try = [
                    '%Y-%m-%d', '%d %B %Y', '%d %b %Y', '%d %m %Y',
                    '%B %d %Y', '%b %d %Y', '%d/%m/%Y', '%d-%m-%Y',
                    '%d %B', '%d %b', '%B %d', '%b %d'
                ]

                for fmt in formats_to_try:
                    try:
                        parsed_date = datetime.strptime(cleaned_date_str, fmt)
                        if '%Y' not in fmt:
                            parsed_date = parsed_date.replace(year=today.year)
                            if parsed_date.date() < today.date():
                                parsed_date = parsed_date.replace(year=today.year + 1)
                        target_date = parsed_date.date()
                        break
                    except ValueError:
                        continue

            if target_date is None:
                logger.error(f"Could not parse date: '{date_str}'")
                return None

            # Parse the time string
            time_str_lower = time_str.lower().strip()
            hour, minute = 14, 0  # Default to 2 PM

            if 'morning' in time_str_lower:
                hour = 10
            elif 'afternoon' in time_str_lower:
                hour = 14
            elif 'evening' in time_str_lower:
                hour = 18
            else:
                time_match = re.search(r'(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', time_str_lower)
                if time_match:
                    hour = int(time_match.group(1))
                    minute = int(time_match.group(2)) if time_match.group(2) else 0

                    # Handle AM/PM
                    if time_match.group(3):
                        if time_match.group(3) == 'pm' and hour != 12:
                            hour += 12
                        elif time_match.group(3) == 'am' and hour == 12:
                            hour = 0
                    elif hour < 8:  # Assume PM for times like "2" or "3"
                        hour += 12

            # Ensure reasonable business hours (9 AM to 6 PM)
            if hour < 9:
                hour = 9
            elif hour > 18:
                hour = 18

            # Combine date and time
            result = datetime.combine(target_date, datetime.min.time().replace(hour=hour, minute=minute))

            logger.info(f"Parsed datetime: '{date_str}' + '{time_str}' → {result}")
            return result

        except Exception as e:
            logger.error(f"Datetime parsing failed: {e}")
            return None

    @staticmethod
    def format_datetime_display(dt: datetime) -> str:
        """Format datetime for display to users"""
        return dt.strftime('%A, %B %d at %I:%M %p')

    @staticmethod
    def format_datetime_email(dt: datetime) -> str:
        """Format datetime for email content"""
        return dt.strftime('%A, %B %d, %Y at %I:%M %p')
