import json
import re
import logging
from typing import Dict, Any, List, Optional
import openai

logger = logging.getLogger(__name__)

class LLMService:
    """Service for handling OpenAI LLM interactions"""

    def __init__(self, api_key: str, model: str = 'gpt-4-turbo'):
        self.client = openai.OpenAI(api_key=api_key)
        self.model = model

    def extract_information_with_llm(self, user_input: str, conversation_context: str, 
                                   current_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract information from user input using LLM"""
        extraction_prompt = f"""
You are helping extract information from a property rental conversation.

Based on the user's latest message, identify ALL information they have provided.

CONVERSATION CONTEXT:
{conversation_context}

LATEST USER MESSAGE: "{user_input}"

CURRENT STORED INFORMATION:
- Full Name: {current_data.get('full_name', 'Not provided')}
- Phone: {current_data.get('phone_number', 'Not provided')}
- Email: {current_data.get('email', 'Not provided')}
- Budget: {current_data.get('budget', 'Not provided')}
- Bedrooms: {current_data.get('bedrooms', 'Not provided')}
- Number of Occupants: {current_data.get('number_of_occupants', 'Not provided')}
- Relationship Status: {current_data.get('relationship_status', 'Not provided')}
- Children Ages: {current_data.get('children_ages', 'Not provided')}
- Move-in Date: {current_data.get('desired_move_in_date', 'Not provided')}
- How Quickly Can Move: {current_data.get('how_quickly_can_move', 'Not provided')}
- Current Living Situation: {current_data.get('current_living_situation', 'Not provided')}
- Right to Rent: {current_data.get('right_to_rent', 'Not provided')}
- Right to Rent Type: {current_data.get('right_to_rent_type', 'Not provided')}
- Job Title: {current_data.get('job_title', 'Not provided')}
- Industry: {current_data.get('industry', 'Not provided')}
- Employment Type: {current_data.get('employment_type', 'Not provided')}
- Annual Income: {current_data.get('gross_annual_income', 'Not provided')}
- Employment Duration: {current_data.get('employment_duration', 'Not provided')}
- Self-Employed Tax Returns: {current_data.get('self_employed_tax_returns', 'Not provided')}
- Preferred Areas: {current_data.get('preferred_areas', 'Not provided')}
- Essential Features: {current_data.get('essential_features', 'Not provided')}
- Pet Requirements: {current_data.get('pet_requirements', 'Not provided')}
- Parking Required: {current_data.get('parking_required', 'Not provided')}
- Garden Required: {current_data.get('garden_required', 'Not provided')}
- Furnished Preference: {current_data.get('furnished_preference', 'Not provided')}

**BE EXTREMELY AGGRESSIVE IN EXTRACTION:**

CRITICAL EMPLOYMENT EXTRACTION (for comprehensive qualification):
- "permanent job", "full time permanent", "permanent contract" → employment_type: "permanent"
- "temporary job", "temp work", "contract work", "6 month contract" → employment_type: "temporary"
- "been there 2 years", "working for 18 months", "3 years in job" → employment_duration: "X years/months"
- "self employed", "freelancer", "own business" → employment_type: "self-employed"

PARKING/GARDEN/PET EXTRACTION:
- "need parking", "must have parking", "parking essential" → parking_required: true
- "no parking needed", "don't need parking" → parking_required: false
- "want garden", "need outdoor space", "garden required" → garden_required: true
- "no garden needed", "garden not important" → garden_required: false
- "have pets", "pet friendly needed", "allow pets" → pet_requirements: "yes"
- "no pets", "don't have pets", "pet free" → pet_requirements: "no"

RIGHT TO RENT EXTRACTION:
- "British passport", "UK citizen", "British citizen" → right_to_rent: true, right_to_rent_type: "British passport"
- "EU passport", "European passport" → right_to_rent: true, right_to_rent_type: "EU passport"
- "visa", "work visa", "student visa" → right_to_rent: true, right_to_rent_type: "visa"

Extract EVERYTHING possible from this message. Return JSON:

{{
"full_name": "string or null",
"phone_number": "string or null",
"email": "string or null",
"budget": "number or null",
"bedrooms": "number or null",
"number_of_occupants": "number or null",
"relationship_status": "string or null",
"children_ages": "string or null",
"desired_move_in_date": "string or null",
"how_quickly_can_move": "string or null",
"current_living_situation": "string or null",
"right_to_rent": "boolean or null",
"right_to_rent_type": "string or null",
"job_title": "string or null",
"industry": "string or null",
"employment_type": "string or null",
"gross_annual_income": "number or null",
"employment_duration": "string or null",
"self_employed_tax_returns": "boolean or null",
"preferred_areas": "array of strings or null",
"essential_features": "string or null",
"pet_requirements": "string or null",
"parking_required": "boolean or null",
"garden_required": "boolean or null",
"furnished_preference": "string or null"
}}

CRITICAL: Extract EVERYTHING mentioned in the message. Don't be conservative.
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": extraction_prompt}],
                temperature=0.3,
                max_tokens=600
            )

            extracted_text = response.choices[0].message.content.strip()
            logger.info(f"LLM extraction raw response: {extracted_text}")

            # Parse JSON from response
            try:
                json_start = extracted_text.find('{')
                json_end = extracted_text.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = extracted_text[json_start:json_end]
                    extracted_data = json.loads(json_str)
                else:
                    extracted_data = {}
            except Exception as json_e:
                logger.error(f"JSON parsing failed: {json_e}")
                extracted_data = {}

            # Aggressive regex fallbacks if LLM extraction failed
            if not extracted_data or len(extracted_data) < 2:
                logger.info("Using aggressive regex fallback")
                extracted_data = self._regex_extraction_fallback(user_input)

            logger.info(f"Final extracted data: {extracted_data}")
            return extracted_data

        except Exception as e:
            logger.error(f"Information extraction failed: {e}", exc_info=True)
            return {}

    def _regex_extraction_fallback(self, user_input: str) -> Dict[str, Any]:
        """Aggressive regex fallback for information extraction"""
        extracted_data = {}

        # Employment type extraction - CRITICAL for qualification
        if 'permanent' in user_input.lower():
            extracted_data['employment_type'] = 'permanent'
        elif any(word in user_input.lower() for word in ['temporary', 'temp', 'contract']):
            extracted_data['employment_type'] = 'temporary'
        elif any(word in user_input.lower() for word in ['self employed', 'freelance', 'own business']):
            extracted_data['employment_type'] = 'self-employed'

        # Duration extraction
        duration_match = re.search(r'(\d+)\s*(years?|months?|yrs?)', user_input, re.IGNORECASE)
        if duration_match:
            extracted_data['employment_duration'] = f"{duration_match.group(1)} {duration_match.group(2)}"

        # Feature requirements
        if 'parking' in user_input.lower():
            if any(word in user_input.lower() for word in ['need', 'require', 'must have', 'essential']):
                extracted_data['parking_required'] = True
            elif any(word in user_input.lower() for word in ['no', 'not needed', "don't need"]):
                extracted_data['parking_required'] = False

        if 'garden' in user_input.lower():
            if any(word in user_input.lower() for word in ['need', 'require', 'must have', 'want']):
                extracted_data['garden_required'] = True
            elif any(word in user_input.lower() for word in ['no', 'not needed', "don't need"]):
                extracted_data['garden_required'] = False

        # Bedroom extraction
        bedroom_patterns = [
            r'(\d+)\s*(?:bhk|BHK|bed|bedroom|bedrooms?)\b',
            r'(?:bhk|BHK|bed|bedroom|bedrooms?)\s*(\d+)',
            r'\b(\d+)\s*(?:bed|bedroom)\b',
            r'studio'
        ]

        for pattern in bedroom_patterns:
            if pattern == r'studio':
                if 'studio' in user_input.lower():
                    extracted_data['bedrooms'] = 0
                    break
            else:
                match = re.search(pattern, user_input, re.IGNORECASE)
                if match:
                    try:
                        bedrooms = int(match.group(1))
                        if 0 <= bedrooms <= 10:
                            extracted_data['bedrooms'] = bedrooms
                            break
                    except:
                        continue

        # Budget extraction
        budget_patterns = [
            r'£?(\d{3,4})\s*(?:pounds?|per month|/month|pcm|pm)?',
            r'(?:budget|max|up to|around|about)\s*£?(\d{3,4})',
            r'(\d+)k\b',
            r'(\d+\.\d+)k\b'
        ]

        for pattern in budget_patterns:
            matches = re.findall(pattern, user_input, re.IGNORECASE)
            for match in matches:
                try:
                    if 'k' in pattern:
                        if '.' in str(match):
                            budget = int(float(match) * 1000)
                        else:
                            budget = int(match) * 1000
                    else:
                        budget = int(match)

                    if 300 <= budget <= 5000:
                        extracted_data['budget'] = budget
                        break
                except:
                    continue
            if extracted_data.get('budget'):
                break

        # Income extraction
        income_patterns = [
            r'(?:earn|make|salary|income|on|getting)?\s*[£]?(\d+)k\b',
            r'(?:earn|make|salary|income|on|getting)?\s*[£]?(\d{2,3}),?(\d{3})\b',
            r'(?:earn|make|salary|income|on|getting)?\s*(\d+)\s*(?:thousand|grand)\b'
        ]

        for pattern in income_patterns:
            matches = re.findall(pattern, user_input.lower())
            for match in matches:
                try:
                    if isinstance(match, tuple):
                        if len(match) == 2:
                            income = int(match[0]) * 1000 + int(match[1])
                        else:
                            income = int(match[0]) * 1000
                    else:
                        if 'k' in user_input.lower():
                            income = int(match) * 1000
                        else:
                            income = int(match)

                    if 15000 <= income <= 200000:
                        extracted_data['gross_annual_income'] = income
                        break
                except:
                    continue

        # Email and phone patterns
        email_match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', user_input)
        if email_match:
            extracted_data['email'] = email_match.group()

        phone_match = re.search(r'\b(?:07\d{9}|\+44\s?7\d{9})\b', user_input)
        if phone_match:
            extracted_data['phone_number'] = phone_match.group()

        return extracted_data

    def answer_general_question(self, query: str) -> str:
        """LLM-powered general question answering with Leicester area expertise"""
        logger.info(f"Answering general question: {query}")

        # Check if this is a location-based query
        location_keywords = ['area', 'areas', 'location', 'where', 'near', 'close to', 'around', 'transport', 'schools', 'shops']
        is_location_query = any(keyword in query.lower() for keyword in location_keywords)

        additional_context = ""
        if is_location_query:
            additional_context = """
Leicester Area Information:
- City Centre (LE1): Shopping, restaurants, excellent transport links, cultural quarter
- Clarendon Park (LE2): Trendy area near Victoria Park, popular with young professionals
- Knighton (LE2): Residential area, good schools, close to Victoria Park
- Highfields (LE2): Close to University of Leicester, diverse community
- Belgrave (LE4): Vibrant cultural area, excellent restaurants and shopping
- Oadby & Wigston: Family-friendly areas with good schools
Transport: Excellent bus network, Leicester railway station connects to London, Birmingham, Nottingham
"""

        answer_prompt = f"""
You are a knowledgeable UK lettings assistant for Leicester properties. Answer this question professionally using UK property terminology:

QUESTION: "{query}"

LEICESTER CONTEXT:
{additional_context}

Provide a helpful, accurate answer about UK rental processes, requirements, or Leicester area information.
Keep it concise and professional. Use terms like "let/letting", "viewing", "tenancy", "right to rent", etc.
If discussing areas, mention transport links, amenities, and property types typically available.
"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": answer_prompt}],
                temperature=0.3,
                max_tokens=400
            )

            answer = response.choices[0].message.content.strip()
            return answer

        except Exception as e:
            logger.error(f"LLM answer generation failed: {e}")
            return "I'd be happy to help with that! Could you give me a bit more detail about what you'd like to know about Leicester properties or the rental process?"
