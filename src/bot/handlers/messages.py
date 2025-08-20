import json
import asyncio
import logging
from datetime import datetime
from typing import Dict, Any
from telegram import Update
from telegram.ext import ContextTypes

from ...models.session import SessionManager
from ...services.weaviate_service import WeaviateService
from ...services.email_service import EmailService
from ...services.calendar_service import CalendarService
from ...services.llm_service import LLMService
from ...utils.datetime_parser import DateTimeParser
from ...utils.formatters import DataFormatter
from config.settings import SCREENING_CRITERIA, PROFESSIONAL_RESPONSES

logger = logging.getLogger(__name__)

class MessageHandlers:
    """Handlers for processing user messages"""

    def __init__(self, session_manager: SessionManager, weaviate_service: WeaviateService,
                 email_service: EmailService, calendar_service: CalendarService,
                 llm_service: LLMService):
        self.session_manager = session_manager
        self.weaviate_service = weaviate_service
        self.email_service = email_service
        self.calendar_service = calendar_service
        self.llm_service = llm_service
        self.screening_criteria = SCREENING_CRITERIA
        self.professional_responses = PROFESSIONAL_RESPONSES

    async def handle_message_llm_native(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Enhanced LLM-native message handling with comprehensive qualification and booking"""
        try:
            user_id = update.effective_user.id
            user_input = update.message.text

            logger.info(f"🔥 LLM NATIVE handling message from user {user_id}: {user_input}")

            session = self.session_manager.get_session(user_id)

            # Add to conversation history
            session.add_conversation_message('user', user_input)

            # Extract information from user input
            recent_context = "\n".join(session.get_recent_context(10))
            extracted_data = self.llm_service.extract_information_with_llm(
                user_input, recent_context, session.data
            )

            # Update session data with extracted information
            for key, value in extracted_data.items():
                if value is not None:
                    session.update_data(key, value)

            # Build comprehensive conversation context
            conversation_context = "\n".join(session.get_recent_context(10))

            # Create comprehensive LLM prompt
            system_prompt = self._create_system_prompt(session.data, conversation_context, user_input)

            # Call LLM with comprehensive tools
            response = self.llm_service.client.chat.completions.create(
                model=self.llm_service.model,
                messages=[{"role": "system", "content": system_prompt}],
                tools=self._get_tools(),
                tool_choice="auto",
                temperature=0.1,
                max_tokens=1000
            )

            assistant_message = response.choices[0].message

            # Process tool calls if any
            if assistant_message.tool_calls:
                tool_responses = []
                for tool_call in assistant_message.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)

                    logger.info(f"🔧 Executing tool: {function_name} with args: {function_args}")

                    # Route to appropriate tool function
                    tool_result = await self._execute_tool_function(
                        function_name, function_args, user_id, session
                    )

                    tool_responses.append({
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "content": tool_result
                    })

                # Generate final response based on tool results
                final_messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "assistant", "content": assistant_message.content, "tool_calls": assistant_message.tool_calls}
                ] + tool_responses + [
                    {"role": "user", "content": f"Based on the tool results above, provide a comprehensive, professional response to the user. Format property results clearly and include all relevant details. Current message: {user_input}"}
                ]

                final_response = self.llm_service.client.chat.completions.create(
                    model=self.llm_service.model,
                    messages=final_messages,
                    temperature=0.3,
                    max_tokens=1200
                )

                final_message = final_response.choices[0].message.content
            else:
                # Direct response without tool calling
                final_message = assistant_message.content or "I'd be happy to help you with your property search in Leicester! Could you tell me a bit about what you're looking for?"

            # Send response to user (handle long messages)
            message_chunks = DataFormatter.chunk_long_message(final_message)
            for i, chunk in enumerate(message_chunks):
                await update.message.reply_text(chunk)
                if i < len(message_chunks) - 1:
                    await asyncio.sleep(1)

            # Add assistant response to conversation history
            session.add_conversation_message('assistant', final_message)

            logger.info(f"✅ LLM native response sent successfully to user {user_id}")

        except Exception as e:
            logger.error(f"LLM native handling failed: {e}", exc_info=True)
            await update.message.reply_text(
                "I apologize, but I'm experiencing technical difficulties. Please try again in a moment or contact our office directly."
            )

    def _create_system_prompt(self, user_data: Dict[str, Any], conversation_context: str, 
                            user_input: str) -> str:
        """Create comprehensive system prompt for LLM"""
        return f"""You are an expert UK property lettings assistant for Tranquility Homes in Leicester.

🏠 COMPANY PROFILE:
- Leicester's leading lettings specialists
- AI-powered property matching
- Professional qualification process
- Comprehensive local knowledge

📋 QUALIFICATION REQUIREMENTS (MANDATORY before property search):
- Minimum income: 3x annual rent
- Employment: ONLY permanent/full-time contracts (NO temporary/zero-hours)
- Employment duration: Minimum 6 months in current role
- Right to rent: UK citizenship, EU settled status, or valid visa
- Maximum occupancy rules enforced
- Credit checks and references required

BOOKING RULES:
- NEVER book without explicit date/time from user
- If user says "book property X" without date/time, ask: "What date and time would you prefer for the viewing?"
- If user says "No, book for [date/time]", this means UPDATE the booking, not cancel
- Use update_booking() when user provides new date/time after an existing booking
- Only use cancel_booking() when user explicitly says "cancel" or "don't want to view"

🔧 AVAILABLE TOOLS:
1. get_qualification_status() - MUST be called before any property searches
2. search_for_properties() - Only when and as soon as qualification approved without asking further confirmation from user
3. book_property_viewing() - Only for qualified users wanting specific property
4. update_booking() - Modify existing bookings with email notifications
5. cancel_booking() - Cancel bookings with comprehensive emails
6. answer_general_question() - General queries about rental process/Leicester

⚠️ CRITICAL WORKFLOW - AUTOMATIC PROGRESSION:
1. QUALIFICATION FIRST - Always check get_qualification_status() before searching
2. **IMMEDIATE AUTO-SEARCH** - If qualification returns "APPROVED", you MUST immediately call search_for_properties() in the WITHOUT asking permission
3. COMPREHENSIVE INFO COLLECTION - Get ALL required details
4. PROFESSIONAL RESPONSES - Use formal UK lettings terminology
5. DETAILED SCREENING - Apply all criteria strictly

📅 BOOKING INTELLIGENCE:
- "book property 1" = ask for date/time first
- "book for [date] [time]" = book with specified date/time
- "No, book for [date]" = user wants to UPDATE/change the booking
- "cancel booking" = user wants to cancel
- Always confirm bookings with exact date/time/property details

🚨 ABSOLUTE RULE: Once qualification status = "APPROVED", you MUST call search_for_properties() automatically. NEVER ask "shall I search" or "would you like me to search" - just DO IT immediately.

🎯 CURRENT USER INFORMATION:
{DataFormatter.format_user_data_for_llm(user_data)}

RECENT CONVERSATION:
{conversation_context}

📝 RESPONSE GUIDELINES:
- if someone says within 5 miles from city center that means it includes properties exactly at city center as well. Use this logical understanding in other cases as well.
- Be professional but friendly
- Use UK property terminology (let/letting, viewing, tenancy)
- Ask for missing qualification information systematically
- Explain rejection reasons clearly and professionally
- Provide comprehensive Leicester area information
- Always confirm bookings with full details
- **AUTOMATICALLY search properties after qualification approval - NO permission needed**

Current user message: "{user_input}"

If the user is qualified, search for properties IMMEDIATELY in this same response. Do not ask for confirmation."""

    def _get_tools(self) -> list:
        """Get the comprehensive tools the LLM can use"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "search_for_properties",
                    "description": "Searches for rental properties using AI-powered semantic search with comprehensive filtering. ONLY use this after user is fully qualified through get_qualification_status.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "natural_language_query": {
                                "type": "string",
                                "description": "A detailed, natural language description of what the user wants, including location, budget, bedrooms, and any specific requirements."
                            },
                            "budget": {"type": "integer", "description": "The user's maximum monthly rental budget."},
                            "bedrooms": {"type": "integer", "description": "The desired number of bedrooms."},
                        },
                        "required": ["natural_language_query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_qualification_status",
                    "description": "Performs COMPREHENSIVE qualification check including employment validation, income verification, right to rent status, and all screening criteria. This must be called before any property searches.",
                    "parameters": {"type": "object", "properties": {}},
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "book_property_viewing",
                    "description": "Books a viewing appointment with comprehensive email confirmations to both client and company. ONLY use after user is qualified and wants to view a specific property.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "property_address": {"type": "string", "description": "The full address of the property to view"},
                            "preferred_date": {"type": "string", "description": "The user's preferred date (e.g., 'tomorrow', 'Friday', 'August 15th')"},
                            "preferred_time": {"type": "string", "description": "The user's preferred time (e.g., '2pm', 'afternoon', '14:00')"},
                        },
                        "required": ["property_address"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "update_booking",
                    "description": "Updates an existing viewing booking with comprehensive email notifications to all parties.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "original_property_address": {"type": "string", "description": "The property address of the original booking"},
                            "original_date": {"type": "string", "description": "The original booking date"},
                            "new_preferred_date": {"type": "string", "description": "The new preferred date"},
                            "new_preferred_time": {"type": "string", "description": "The new preferred time"},
                        },
                        "required": ["original_property_address", "new_preferred_date", "new_preferred_time"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "cancel_booking",
                    "description": "Cancels an existing viewing booking with comprehensive email notifications to all parties.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "property_address": {"type": "string", "description": "The property address of the booking to cancel"},
                            "booking_date": {"type": "string", "description": "The date of the booking to cancel"},
                            "reason": {"type": "string", "description": "Optional reason for cancellation"},
                        },
                        "required": ["property_address", "booking_date"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "answer_general_question",
                    "description": "Provides helpful answers to general questions about the rental process, company policies, or the local Leicester area.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "The user's specific question."},
                        },
                        "required": ["query"],
                    },
                },
            },
        ]

    async def _execute_tool_function(self, function_name: str, function_args: Dict[str, Any],
                                   user_id: int, session) -> str:
        """Execute the appropriate tool function and return result as JSON string"""
        if function_name == "get_qualification_status":
            return self._get_qualification_status(user_id, session)

        elif function_name == "search_for_properties":
            extracted_location = DataFormatter.extract_location_from_query(
                function_args.get('natural_language_query', '')
            )
            result = self.weaviate_service.search_properties_vector(
                natural_language_query=function_args.get('natural_language_query'),
                budget=function_args.get('budget'),
                bedrooms=function_args.get('bedrooms'),
                user_id=user_id,
                override_location=extracted_location,
                user_data=session.data
            )
            return json.dumps(result)

        elif function_name == "book_property_viewing":
            return await self._book_property_viewing(
                user_id=user_id,
                session=session,
                property_address=function_args.get('property_address'),
                preferred_date=function_args.get('preferred_date'),
                preferred_time=function_args.get('preferred_time')
            )

        elif function_name == "update_booking":
            return await self._update_booking(
                user_id=user_id,
                session=session,
                original_property_address=function_args.get('original_property_address'),
                original_date=function_args.get('original_date'),
                new_preferred_date=function_args.get('new_preferred_date'),
                new_preferred_time=function_args.get('new_preferred_time')
            )

        elif function_name == "cancel_booking":
            return await self._cancel_booking(
                user_id=user_id,
                session=session,
                property_address=function_args.get('property_address'),
                booking_date=function_args.get('booking_date'),
                reason=function_args.get('reason')
            )

        elif function_name == "answer_general_question":
            answer = self.llm_service.answer_general_question(
                query=function_args.get('query')
            )
            return json.dumps({
                "status": "success",
                "answer": answer
            })

        else:
            return json.dumps({"status": "error", "message": "Unknown function"})

    def _get_qualification_status(self, user_id: int, session) -> str:
        """COMPREHENSIVE qualification status check"""
        logger.info(f"TOOL CALLED: get_qualification_status for user {user_id}")

        data = session.data

        # Comprehensive mandatory fields
        required_fields = {
            'full_name': data.get('full_name'),
            'phone_number': data.get('phone_number'),
            'email': data.get('email'),
            'budget': data.get('budget'),
            'bedrooms': data.get('bedrooms'),
            'number_of_occupants': data.get('number_of_occupants'),
            'relationship_status': data.get('relationship_status'),
            'desired_move_in_date': data.get('desired_move_in_date'),
            'how_quickly_can_move': data.get('how_quickly_can_move'),
            'current_living_situation': data.get('current_living_situation'),
            'right_to_rent': data.get('right_to_rent'),
            'right_to_rent_type': data.get('right_to_rent_type'),
            'job_title': data.get('job_title'),
            'industry': data.get('industry'),
            'employment_type': data.get('employment_type'),
            'gross_annual_income': data.get('gross_annual_income'),
            'employment_duration': data.get('employment_duration'),
            'preferred_areas': data.get('preferred_areas'),
            'parking_required': data.get('parking_required'),
            'garden_required': data.get('garden_required'),
            'pet_requirements': data.get('pet_requirements'),
            'furnished_preference': data.get('furnished_preference'),
        }

        # Check for missing information
        missing_fields = [field for field, value in required_fields.items() if value is None]

        if missing_fields:
            friendly_names = {
                'full_name': 'full name',
                'phone_number': 'phone number',
                'gross_annual_income': 'annual income',
                'right_to_rent': 'right to rent status',
                'number_of_occupants': 'number of occupants',
                'employment_type': 'employment type (permanent/temporary)',
                'relationship_status': 'relationship status',
                'desired_move_in_date': 'desired move-in date',
                'how_quickly_can_move': 'how quickly you can move',
                'current_living_situation': 'current living situation',
                'right_to_rent_type': 'right to rent documentation type',
                'job_title': 'job title',
                'industry': 'industry you work in',
                'employment_duration': 'how long you have been in your current job',
                'preferred_areas': 'preferred areas in Leicester',
                'parking_required': 'parking requirements',
                'garden_required': 'garden preferences',
                'pet_requirements': 'pet requirements',
                'furnished_preference': 'furnished or unfurnished preference',
            }

            missing_friendly = [friendly_names.get(field, field.replace('_', ' ')) for field in missing_fields]

            return json.dumps({
                "status": "information_incomplete",
                "missing_fields": missing_fields,
                "can_proceed": False,
                "message": f"I still need some information from you to proceed: {', '.join(missing_friendly)}.",
                "next_action": "collect_information"
            })

        # Comprehensive qualification checks
        try:
            budget = data.get('budget', 0)
            annual_income = data.get('gross_annual_income', 0)
            employment_type = str(data.get('employment_type', '')).lower()
            right_to_rent = data.get('right_to_rent')
            occupants = data.get('number_of_occupants', 0)
            bedrooms = data.get('bedrooms', 0)
            employment_duration = str(data.get('employment_duration', '')).lower()

            # Income check
            required_income = budget * 12 * self.screening_criteria['min_income_multiplier']
            income_ok = annual_income >= required_income

            # Employment type check
            approved_types = [emp.lower() for emp in self.screening_criteria['employment_types_approved']]
            rejected_types = [emp.lower() for emp in self.screening_criteria['employment_types_rejected']]
            employment_ok = any(approved in employment_type for approved in approved_types) and \
                           not any(rejected in employment_type for rejected in rejected_types)

            # Employment duration check
            duration_ok = True
            if 'month' in employment_duration:
                try:
                    import re
                    months = int(re.findall(r'\d+', employment_duration)[0])
                    duration_ok = months >= self.screening_criteria['min_employment_duration_months']
                except:
                    duration_ok = False
            elif 'year' in employment_duration:
                duration_ok = True
            elif 'week' in employment_duration:
                try:
                    import re
                    weeks = int(re.findall(r'\d+', employment_duration)[0])
                    duration_ok = weeks >= 26
                except:
                    duration_ok = False

            # Right to rent check
            right_to_rent_ok = right_to_rent is True or str(right_to_rent).lower() in ['true', 'yes', '1', 'confirmed']

            # Occupancy check
            max_occupancy = self.screening_criteria['max_occupancy_rules'].get(bedrooms, bedrooms * 2)
            occupancy_ok = occupants <= max_occupancy

            # Self-employed check
            self_employed_ok = True
            if 'self' in employment_type:
                tax_returns = data.get('self_employed_tax_returns')
                self_employed_ok = tax_returns is True or str(tax_returns).lower() in ['true', 'yes', '1', 'confirmed']

            # Final qualification decision
            all_criteria_met = (income_ok and employment_ok and duration_ok and
                              right_to_rent_ok and occupancy_ok and self_employed_ok)

            if all_criteria_met:
                logger.info(f"✅ User {user_id} APPROVED - all criteria met")
                session.state = 'qualified'
                session.data['qualification_status'] = 'APPROVED'
                session.data['is_qualified'] = True

                return json.dumps({
                    "status": "APPROVED",
                    "message": "Excellent! You meet all our qualification criteria. I can now search for suitable properties for you.",
                    "can_proceed": True,
                    "next_action": "search_properties",
                    "criteria_met": {
                        "income": income_ok,
                        "employment": employment_ok,
                        "employment_duration": duration_ok,
                        "right_to_rent": right_to_rent_ok,
                        "occupancy": occupancy_ok,
                        "self_employed": self_employed_ok
                    }
                })
            else:
                # Detailed rejection messages
                if not income_ok:
                    rejection_message = self.professional_responses['income_rejection'].format(
                        rent=budget, required_income=required_income
                    )
                elif not employment_ok:
                    rejection_message = self.professional_responses['employment_rejection']
                elif not duration_ok:
                    rejection_message = self.professional_responses['employment_duration_rejection']
                elif not right_to_rent_ok:
                    rejection_message = self.professional_responses['right_to_rent_rejection']
                elif not occupancy_ok:
                    rejection_message = self.professional_responses['occupancy_rejection'].format(
                        max_occupants=max_occupancy, requested_occupants=occupants
                    )
                else:
                    rejection_message = "Thank you for your interest. Unfortunately, you don't meet our current qualification criteria."

                logger.info(f"❌ User {user_id} REJECTED - criteria not met")
                session.data['qualification_status'] = 'REJECTED'

                return json.dumps({
                    "status": "REJECTED",
                    "message": rejection_message,
                    "can_proceed": False,
                    "next_action": "end_conversation",
                    "criteria_met": {
                        "income": income_ok,
                        "employment": employment_ok,
                        "employment_duration": duration_ok,
                        "right_to_rent": right_to_rent_ok,
                        "occupancy": occupancy_ok,
                        "self_employed": self_employed_ok
                    }
                })

        except Exception as e:
            logger.error(f"Qualification check failed: {e}")
            return json.dumps({
                "status": "error",
                "can_proceed": False,
                "message": "I had trouble checking your qualifications. Please verify your information and try again."
            })

    async def _book_property_viewing(self, user_id: int, session, property_address: str,
                                   preferred_date: str = None, preferred_time: str = None) -> str:
        """Enhanced booking with comprehensive qualification check and detailed email notifications"""
        logger.info(f"TOOL CALLED: book_property_viewing for {property_address} by user {user_id}")

        # Check qualification
        qual_check = json.loads(self._get_qualification_status(user_id, session))
        if not qual_check.get('can_proceed', False) or qual_check.get('status') != 'APPROVED':
            return json.dumps({
                "status": "qualification_required",
                "message": f"I cannot book viewings yet. {qual_check.get('message', 'Please complete the qualification process first.')}"
            })

        # Check if date/time is provided
        if not preferred_date:
            return json.dumps({
                "status": "date_required",
                "message": "I need to know your preferred date and time for the viewing. When would you like to view this property?"
            })

        # Use session data for contact info
        contact_phone = session.data.get('phone_number')
        contact_email = session.data.get('email')
        if not contact_phone or not contact_email:
            return json.dumps({
                "status": "contact_info_missing",
                "message": "I need your phone number and email address to book the viewing."
            })

        # Parse date/time
        start_time = DateTimeParser.parse_datetime(preferred_date, preferred_time or "14:00")
        if not start_time:
            return json.dumps({
                "status": "invalid_datetime",
                "message": "Could not understand the date/time. Please specify like 'tomorrow 2pm' or 'Friday at 14:00'"
            })

        end_time = start_time + datetime.timedelta(minutes=30)
        formatted_time = DateTimeParser.format_datetime_display(start_time)

        try:
            # Get property details for enhanced emails
            property_details = self.weaviate_service.get_property_details_from_weaviate(property_address)

            # Create calendar event
            event_title = f"Property Viewing: {property_address}"
            event_description = f"Viewing for {property_address} with client (User ID: {user_id}).\nContact: {contact_phone}, {contact_email}"
            calendar_event = None

            if self.calendar_service.is_available():
                calendar_event = self.calendar_service.create_calendar_event(
                    title=event_title,
                    description=event_description,
                    start_time=start_time,
                    end_time=end_time,
                    attendee_email=contact_email,
                    location=property_address
                )

            # Send comprehensive booking emails
            self.email_service.send_comprehensive_booking_emails(
                property_address=property_address,
                property_details=property_details,
                start_time=start_time,
                contact_phone=contact_phone,
                contact_email=contact_email,
                calendar_event=calendar_event,
                user_data=session.data
            )

            return json.dumps({
                "status": "success",
                "message": f"Excellent! I've booked your viewing for {property_address} on {formatted_time}. You'll receive detailed confirmation emails shortly at {contact_email}.",
                "booking_details": {
                    "property": property_address,
                    "datetime": formatted_time,
                    "duration": "30 minutes"
                }
            })

        except Exception as e:
            logger.error(f"Booking failed: {e}")
            return json.dumps({
                "status": "failed",
                "message": f"I couldn't complete the booking right now. Please try again or contact us directly."
            })

    async def _update_booking(self, user_id: int, session, original_property_address: str,
                            original_date: str, new_preferred_date: str, new_preferred_time: str) -> str:
        """Comprehensive booking update with detailed email notifications"""
        logger.info(f"TOOL CALLED: update_booking for user {user_id}")

        # Check qualification
        qual_check = json.loads(self._get_qualification_status(user_id, session))
        if not qual_check.get('can_proceed', False):
            return json.dumps({
                "status": "qualification_required",
                "message": f"I cannot update bookings yet. {qual_check.get('message')}"
            })

        contact_email = session.data.get('email')
        contact_phone = session.data.get('phone_number')

        try:
            # Parse new datetime
            new_datetime = DateTimeParser.parse_datetime(new_preferred_date, new_preferred_time)
            if not new_datetime:
                return json.dumps({
                    "status": "invalid_datetime",
                    "message": "I couldn't understand the new date/time format. Please specify like 'tomorrow 2pm' or 'Friday at 14:00'"
                })

            # Check availability
            if self.calendar_service.is_available():
                if self.calendar_service.check_calendar_conflicts(new_datetime, new_datetime + datetime.timedelta(minutes=30)):
                    return json.dumps({
                        "status": "time_not_available",
                        "message": f"Unfortunately, {DateTimeParser.format_datetime_display(new_datetime)} is already booked. Please suggest an alternative time."
                    })

            # Get property details for enhanced emails
            property_details = self.weaviate_service.get_property_details_from_weaviate(original_property_address)

            # Send comprehensive update emails
            self.email_service.send_comprehensive_update_emails(
                original_property_address=original_property_address,
                original_date=original_date,
                new_datetime=new_datetime,
                contact_email=contact_email,
                contact_phone=contact_phone,
                user_data=session.data,
                property_details=property_details
            )

            return json.dumps({
                "status": "success",
                "message": f"Perfect! Your viewing for {original_property_address} has been updated to {DateTimeParser.format_datetime_display(new_datetime)}. Comprehensive confirmation emails have been sent to all parties.",
                "new_datetime": DateTimeParser.format_datetime_display(new_datetime),
                "updated_property": original_property_address
            })

        except Exception as e:
            logger.error(f"Booking update failed: {e}")
            return json.dumps({
                "status": "error",
                "message": "I'm having trouble updating your booking. Please try again or contact us directly."
            })

    async def _cancel_booking(self, user_id: int, session, property_address: str,
                            booking_date: str, reason: str = None) -> str:
        """Comprehensive booking cancellation with detailed email notifications"""
        logger.info(f"TOOL CALLED: cancel_booking for user {user_id}")

        try:
            contact_email = session.data.get('email')
            contact_phone = session.data.get('phone_number')

            # Get property details for enhanced emails
            property_details = self.weaviate_service.get_property_details_from_weaviate(property_address)

            # Send comprehensive cancellation emails
            self.email_service.send_comprehensive_cancellation_emails(
                property_address=property_address,
                booking_date=booking_date,
                contact_email=contact_email,
                contact_phone=contact_phone,
                reason=reason,
                user_data=session.data,
                property_details=property_details
            )

            return json.dumps({
                "status": "success",
                "message": f"Your viewing for {property_address} has been cancelled successfully. Comprehensive confirmation emails have been sent to all parties. We're here to help if you'd like to search for other properties or reschedule.",
                "cancelled_property": property_address,
                "alternative_actions": "Would you like me to search for similar properties or help with anything else?"
            })

        except Exception as e:
            logger.error(f"Booking cancellation failed: {e}")
            return json.dumps({
                "status": "error",
                "message": "I'm having trouble cancelling your booking. Please try again or contact us directly."
            })
