from typing import Dict, Any, List
import re

class DataFormatter:
    """Utility class for formatting data for display and processing"""

    @staticmethod
    def format_user_data_for_llm(user_data: Dict[str, Any]) -> str:
        """Format user data for LLM context"""
        if not user_data:
            return "No information collected yet."

        formatted = []

        # Contact Information
        if user_data.get('full_name'):
            formatted.append(f"Name: {user_data['full_name']}")
        if user_data.get('phone_number'):
            formatted.append(f"Phone: {user_data['phone_number']}")
        if user_data.get('email'):
            formatted.append(f"Email: {user_data['email']}")

        # Property Requirements
        if user_data.get('budget'):
            formatted.append(f"Budget: £{user_data['budget']}/month")
        if user_data.get('bedrooms'):
            formatted.append(f"Bedrooms: {user_data['bedrooms']}")
        if user_data.get('preferred_areas'):
            formatted.append(f"Preferred Areas: {user_data['preferred_areas']}")

        # Occupancy Details
        if user_data.get('number_of_occupants'):
            formatted.append(f"Occupants: {user_data['number_of_occupants']}")
        if user_data.get('relationship_status'):
            formatted.append(f"Relationship: {user_data['relationship_status']}")

        # Employment & Income - CRITICAL for qualification
        if user_data.get('employment_type'):
            formatted.append(f"Employment Type: {user_data['employment_type']}")
        if user_data.get('gross_annual_income'):
            formatted.append(f"Annual Income: £{user_data['gross_annual_income']}")
        if user_data.get('employment_duration'):
            formatted.append(f"Employment Duration: {user_data['employment_duration']}")

        # Legal Status
        if user_data.get('right_to_rent'):
            formatted.append(f"Right to Rent: {user_data['right_to_rent']}")

        # Timeline
        if user_data.get('desired_move_in_date'):
            formatted.append(f"Move-in Date: {user_data['desired_move_in_date']}")

        # Features
        feature_prefs = []
        if user_data.get('parking_required') is not None:
            feature_prefs.append(f"Parking: {'Required' if user_data['parking_required'] else 'Not needed'}")
        if user_data.get('garden_required') is not None:
            feature_prefs.append(f"Garden: {'Required' if user_data['garden_required'] else 'Not needed'}")
        if user_data.get('pet_requirements'):
            feature_prefs.append(f"Pets: {user_data['pet_requirements']}")
        if user_data.get('furnished_preference'):
            feature_prefs.append(f"Furnished: {user_data['furnished_preference']}")

        if feature_prefs:
            formatted.append("Features: " + ", ".join(feature_prefs))

        return "\n".join(formatted) if formatted else "No information collected yet."

    @staticmethod
    def extract_location_from_query(query: str) -> str:
        """Extract specific location from user query"""
        query_lower = query.lower()

        # Location extraction patterns
        location_patterns = [
            r"(?:show|find|search)?\s*(?:in|at|near)\s+([a-zA-Z\s]+?)(?:\s|$|,|\.|!|\?)",
            r"(?:properties|property|homes|flats|houses)\s+(?:in|at|near)\s+([a-zA-Z\s]+?)(?:\s|$|,|\.|!|\?)",
        ]

        for pattern in location_patterns:
            match = re.search(pattern, query_lower)
            if match:
                location = match.group(1).strip()
                # Clean up common words
                location = re.sub(r'\b(leicester|area|areas?)\b', '', location).strip()
                if location and len(location) > 2:
                    return location

        # Check for direct area mentions
        leicester_areas = [
            'city centre', 'city center', 'centre', 'center',
            'clarendon park', 'knighton', 'stoneygate', 'highfields',
            'belgrave', 'oadby', 'wigston', 'evington', 'evingston',
            'new parks', 'braunstone', 'western park', 'fosse road',
            'spinney hills', 'thurnby lodge', 'rushey mead'
        ]

        for area in leicester_areas:
            if area in query_lower:
                return area

        return None

    @staticmethod
    def enhance_query_with_leicester_areas(query: str, preferred_areas: List[str]) -> str:
        """Enhanced Leicester area mapping for better semantic search"""
        if not preferred_areas:
            return f"{query} Leicester properties rental"

        # Comprehensive Leicester area mapping
        location_mapping = {
            'city centre': ['LE1', 'city centre', 'cultural quarter', 'new walk', 'charles street'],
            'city center': ['LE1', 'city centre', 'cultural quarter', 'new walk', 'charles street'],
            'town centre': ['LE1', 'city centre', 'cultural quarter', 'new walk', 'charles street'],
            'centre': ['LE1', 'city centre', 'cultural quarter', 'new walk', 'charles street'],
            'center': ['LE1', 'city centre', 'cultural quarter', 'new walk', 'charles street'],
            'university': ['LE1', 'LE2', 'highfields', 'university', 'campus'],
            'victoria park': ['clarendon park', 'knighton', 'stoneygate', 'LE2'],
            'le2': ['LE2', 'knighton', 'stoneygate', 'clarendon park'],
            'le3': ['LE3', 'braunstone', 'western park', 'fosse road'],
            'le4': ['LE4', 'belgrave', 'rushey mead', 'abbey lane'],
            'le5': ['LE5', 'spinney hills', 'evington', 'thurnby lodge'],
            'oadby': ['oadby', 'wigston', 'LE2', 'south leicester'],
            'wigston': ['wigston', 'oadby', 'LE2', 'south leicester'],
            'evington': ['evington', 'LE5', 'spinney hills'],
            'evingston': ['evington', 'LE5', 'spinney hills'],  # Handle misspelling
            'highfields': ['highfields', 'spinney hills', 'LE2', 'university'],
            'belgrave': ['belgrave', 'LE4', 'rushey mead'],
            'knighton': ['knighton', 'stoneygate', 'clarendon park', 'LE2'],
            'clarendon park': ['clarendon park', 'knighton', 'LE2', 'victoria park'],
            'stoneygate': ['stoneygate', 'knighton', 'clarendon park', 'LE2']
        }

        enhanced_locations = []
        areas_to_process = preferred_areas if isinstance(preferred_areas, list) else [preferred_areas]

        for area in areas_to_process:
            area_lower = str(area).lower().strip()
            if area_lower in location_mapping:
                enhanced_locations.extend(location_mapping[area_lower])
            else:
                enhanced_locations.append(area)

        # Remove duplicates while preserving order
        unique_locations = list(dict.fromkeys(enhanced_locations))

        # Add location context to the query for better semantic matching
        location_context = " ".join(unique_locations)
        enhanced_query = f"{query} near {location_context} Leicester area properties rental"

        return enhanced_query

    @staticmethod
    def chunk_long_message(message: str, chunk_size: int = 4096) -> List[str]:
        """Split long messages into chunks for Telegram"""
        if len(message) <= chunk_size:
            return [message]

        return [message[i:i+chunk_size] for i in range(0, len(message), chunk_size)]
