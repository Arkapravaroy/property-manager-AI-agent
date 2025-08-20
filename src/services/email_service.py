import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class EmailService:
    """Service for handling email notifications"""

    def __init__(self, smtp_server: str, smtp_port: int, email_user: str, 
                 email_password: str, company_email: str):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.email_user = email_user
        self.email_password = email_password
        self.company_email = company_email
        self._test_email_config()

    def _test_email_config(self) -> bool:
        """Test email configuration at startup"""
        if not self.email_user or not self.email_password:
            logger.error("❌ EMAIL CONFIGURATION MISSING - emails will not be sent!")
            return False
        logger.info(f"✅ Email configured: {self.email_user}")
        return True

    def send_email(self, to_email: str, subject: str, body: str) -> bool:
        """Send email with comprehensive error handling"""
        if not self.email_user or not self.email_password:
            logger.error("Email credentials not configured")
            return False

        try:
            msg = MIMEMultipart()
            msg['From'] = self.email_user
            msg['To'] = to_email
            msg['Subject'] = subject

            msg.attach(MIMEText(body, 'plain'))

            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_user, self.email_password)
                server.send_message(msg)

            logger.info(f"✅ Email sent successfully to {to_email}")
            return True

        except Exception as e:
            logger.error(f"Email sending failed to {to_email}: {e}")
            return False

    def send_comprehensive_booking_emails(self, property_address: str, property_details: Dict[str, Any], 
                                        start_time: datetime, contact_phone: str, contact_email: str,
                                        calendar_event: Optional[Dict], user_data: Dict[str, Any]):
        """Send comprehensive booking email notifications"""
        logger.info("🔥 SENDING COMPREHENSIVE BOOKING EMAILS")

        try:
            formatted_time = start_time.strftime('%A, %B %d, %Y at %I:%M %p')

            # Get the most detailed address available
            detailed_address = (
                property_details.get('detailed_address') or
                property_details.get('address') or
                property_address
            )
            full_location = property_details.get('full_location', f"{detailed_address}, Leicester")

            # DETAILED COMPANY EMAIL
            company_subject = f"🏠 NEW VIEWING BOOKED: {detailed_address}"
            company_body = self._create_company_booking_email(
                detailed_address, full_location, property_details, 
                formatted_time, user_data, contact_phone, contact_email, calendar_event
            )

            self.send_email(self.company_email, company_subject, company_body)
            logger.info(f"✅ Comprehensive company email sent to {self.company_email}")

            # PROFESSIONAL CLIENT EMAIL
            if contact_email:
                client_subject = "🏠 Your Viewing Confirmation - Tranquility Homes Leicester"
                client_body = self._create_client_booking_email(
                    detailed_address, full_location, property_details,
                    formatted_time, user_data
                )

                self.send_email(contact_email, client_subject, client_body)
                logger.info(f"✅ Comprehensive client email sent to {contact_email}")

        except Exception as e:
            logger.error(f"Comprehensive booking emails failed: {e}")
            # Try basic fallback
            try:
                detailed_address = property_details.get('detailed_address', property_address)
                basic_subject = f"Viewing Booked - {detailed_address}"
                basic_body = f"Viewing booked for {detailed_address} on {formatted_time}"
                self.send_email(self.company_email, basic_subject, basic_body)
                if contact_email:
                    self.send_email(contact_email, basic_subject, basic_body)
            except:
                logger.error("Even fallback booking email failed")

    def _create_company_booking_email(self, detailed_address: str, full_location: str,
                                    property_details: Dict, formatted_time: str, 
                                    user_data: Dict, contact_phone: str, contact_email: str,
                                    calendar_event: Optional[Dict]) -> str:
        """Create detailed company booking email"""
        return f"""🔥 NEW PROPERTY VIEWING BOOKING - Action Required

📍 PROPERTY DETAILS:
- Full Address: {detailed_address}
- Complete Location: {full_location}
- Property ID: {property_details.get('propertyId', 'N/A')}
- Bedrooms: {property_details.get('bedrooms', 'N/A')}
- Monthly Rent: £{property_details.get('rent', 'N/A')}
- Property Type: {property_details.get('propertyType', 'N/A')}
- Area: {property_details.get('area', 'N/A')}

📅 VIEWING DETAILS:
- Date & Time: {formatted_time}
- Duration: 30 minutes
- Meeting Location: {full_location}

👤 CLIENT INFORMATION:
- Name: {user_data.get('full_name', 'Not provided')}
- Phone: {contact_phone}
- Email: {contact_email}

💰 QUALIFICATION SUMMARY:
- Budget: £{user_data.get('budget', 'N/A')}/month
- Annual Income: £{user_data.get('gross_annual_income', 'N/A')}
- Employment: {user_data.get('employment_type', 'N/A')} ({user_data.get('employment_duration', 'N/A')})
- Occupants: {user_data.get('number_of_occupants', 'N/A')}
- Move-in Date: {user_data.get('desired_move_in_date', 'N/A')}

🏠 CLIENT REQUIREMENTS:
- Areas: {user_data.get('preferred_areas', 'Not specified')}
- Parking: {user_data.get('parking_required', 'Not specified')}
- Garden: {user_data.get('garden_required', 'Not specified')}
- Pets: {user_data.get('pet_requirements', 'Not specified')}
- Furnished: {user_data.get('furnished_preference', 'Not specified')}

📅 CALENDAR EVENT: {calendar_event.get('htmlLink', 'Failed to create') if calendar_event else 'Failed to create'}

⚠️ ACTION REQUIRED:
- Confirm availability and prepare property keys for {detailed_address}
- Review client qualification summary above
- Prepare property information pack
- Set reminder for viewing appointment
- GPS/Directions: {full_location}

Generated by: Tranquility Homes AI Assistant
Booking Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

    def _create_client_booking_email(self, detailed_address: str, full_location: str,
                                   property_details: Dict, formatted_time: str, 
                                   user_data: Dict) -> str:
        """Create professional client booking email"""
        return f"""Dear {user_data.get('full_name', 'Valued Client')},

Thank you for your interest in our property! This email confirms your viewing appointment.

📍 PROPERTY DETAILS:
Full Address: {detailed_address}
Complete Location: {full_location}
Bedrooms: {property_details.get('bedrooms', 'Contact us for details')}
Monthly Rent: £{property_details.get('rent', 'Contact us for details')}
Property Type: {property_details.get('propertyType', 'Contact us for details')}
Area: {property_details.get('area', 'Leicester')}

📅 YOUR VIEWING APPOINTMENT:
Date & Time: {formatted_time}
Duration: 30 minutes
Meeting Location: {full_location}
Property Address: {detailed_address}

📍 DIRECTIONS & LOCATION:
- Full Address: {detailed_address}
- Area: {property_details.get('area', 'Leicester')}
- You can use GPS/Maps with: {full_location}

📋 IMPORTANT REMINDERS:
• Please arrive 5 minutes early at {detailed_address}
• Bring valid photo identification (passport or driving licence)
• Feel free to ask questions during the viewing
• Take your time to explore the property
• Ask about local amenities and transport links

📞 CONTACT INFORMATION:
Email: {self.company_email}
Emergency Contact: Please call our office

🏠 ABOUT TRANQUILITY HOMES:
We are Leicester's trusted lettings specialists, committed to helping you find your perfect home. Our team has extensive local knowledge and will ensure your viewing experience is informative and helpful.

📝 NEXT STEPS:
After your viewing at {detailed_address}, if you're interested, we can discuss:
- Application process and required documentation
- Tenancy terms and move-in dates
- Any questions about the property or local area

We look forward to showing you this lovely property at {detailed_address}!

Best regards,
The Tranquility Homes Team
Leicester Property Specialists

---
This is an automated confirmation. Please keep this email for your records.
Property Address: {detailed_address}
Booking Reference: TH-{datetime.now().strftime('%Y%m%d-%H%M%S')}
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

    def send_comprehensive_update_emails(self, original_property_address: str, original_date: str,
                                       new_datetime: datetime, contact_email: str, contact_phone: str,
                                       user_data: Dict, property_details: Dict):
        """Send comprehensive update email notifications"""
        logger.info("🔥 SENDING COMPREHENSIVE UPDATE EMAILS")

        try:
            formatted_new_time = new_datetime.strftime('%A, %B %d, %Y at %I:%M %p')
            detailed_address = property_details.get('detailed_address', original_property_address)
            full_location = property_details.get('full_location', f"{detailed_address}, Leicester")

            # Company update email
            company_subject = f"🔄 VIEWING UPDATED: {detailed_address}"
            company_body = f"""🔄 VIEWING RESCHEDULED - Calendar Update Required

📍 PROPERTY DETAILS:
- Full Address: {detailed_address}
- Complete Location: {full_location}
- Property ID: {property_details.get('propertyId', 'N/A')}

📅 SCHEDULE CHANGE:
- Property Location: {full_location}
- Original Date: {original_date}
- NEW Date & Time: {formatted_new_time}
- Duration: 30 minutes

👤 CLIENT DETAILS:
- Name: {user_data.get('full_name', 'Not provided')}
- Phone: {contact_phone or 'Not provided'}
- Email: {contact_email or 'Not provided'}

⚠️ ACTION REQUIRED:
• Update your calendar system immediately
• Confirm availability for new time slot at {detailed_address}
• GPS/Directions: {full_location}

Generated by: Tranquility Homes AI Assistant
Update Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

            self.send_email(self.company_email, company_subject, company_body)

            # Client update email
            if contact_email:
                client_subject = "🔄 Your Viewing Has Been Updated - Tranquility Homes"
                client_body = f"""Dear {user_data.get('full_name', 'Valued Client')},

Your property viewing has been successfully rescheduled as requested!

📍 PROPERTY DETAILS:
Full Address: {detailed_address}
Complete Location: {full_location}

📅 UPDATED VIEWING APPOINTMENT:
NEW Date & Time: {formatted_new_time}
Duration: 30 minutes
Meeting Location: {detailed_address}

We look forward to seeing you at the new time at {detailed_address}!

Best regards,
The Tranquility Homes Team
"""

                self.send_email(contact_email, client_subject, client_body)

        except Exception as e:
            logger.error(f"Comprehensive update emails failed: {e}")

    def send_comprehensive_cancellation_emails(self, property_address: str, booking_date: str,
                                             contact_email: str, contact_phone: str, reason: str,
                                             user_data: Dict, property_details: Dict):
        """Send comprehensive cancellation email notifications"""
        logger.info("🔥 SENDING COMPREHENSIVE CANCELLATION EMAILS")

        try:
            # Company cancellation email
            company_subject = f"❌ VIEWING CANCELLED: {property_address}"
            company_body = f"""❌ VIEWING CANCELLATION - Calendar Update Required

📍 PROPERTY DETAILS:
- Address: {property_address}
- Original Date: {booking_date}
- Status: CANCELLED
- Reason: {reason or 'No reason provided'}

👤 CLIENT DETAILS:
- Name: {user_data.get('full_name', 'Not provided')}
- Phone: {contact_phone or 'Not provided'}
- Email: {contact_email or 'Not provided'}

⚠️ ACTION REQUIRED:
• Remove appointment from calendar system
• Update property availability status

Generated by: Tranquility Homes AI Assistant
Cancellation processed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

            self.send_email(self.company_email, company_subject, company_body)

            # Client cancellation email
            if contact_email:
                client_subject = "❌ Your Viewing Cancellation Confirmed - Tranquility Homes"
                client_body = f"""Dear {user_data.get('full_name', 'Valued Client')},

This email confirms that your property viewing has been cancelled as requested.

📍 CANCELLED VIEWING DETAILS:
Property: {property_address}
Original Date: {booking_date}
Cancellation Confirmed: {datetime.now().strftime('%A, %B %d, %Y at %I:%M %p')}

We understand that circumstances can change, and we're here to help whenever you're ready.

Best regards,
The Tranquility Homes Team
Leicester's Trusted Property Specialists
"""

                self.send_email(contact_email, client_subject, client_body)

        except Exception as e:
            logger.error(f"Comprehensive cancellation emails failed: {e}")
