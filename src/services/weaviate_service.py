import json
import logging
from typing import Dict, List, Any, Optional

import weaviate
import weaviate.classes as wvc
from weaviate.auth import AuthApiKey
from weaviate.classes.query import Filter

from ..utils.formatters import DataFormatter

logger = logging.getLogger(__name__)

class WeaviateService:
    """Service for handling Weaviate vector database operations"""

    def __init__(self, wcs_url: str, wcs_api_key: str, openai_api_key: str):
        self.client = None
        self._connect_to_weaviate(wcs_url, wcs_api_key, openai_api_key)

    def _connect_to_weaviate(self, wcs_url: str, wcs_api_key: str, openai_api_key: str):
        """Connect to Weaviate Cloud Service"""
        try:
            self.client = weaviate.connect_to_wcs(
                cluster_url=wcs_url,
                auth_credentials=AuthApiKey(wcs_api_key),
                headers={"X-OpenAI-Api-Key": openai_api_key}
            )
            logger.info("✅ Successfully connected to Weaviate Cloud Service (v4 client).")
        except Exception as e:
            logger.error(f"❌ FAILED to connect to Weaviate: {e}")
            self.client = None

    def is_connected(self) -> bool:
        """Check if Weaviate client is connected"""
        return self.client is not None and self.client.is_connected()

    def search_properties_vector(self, natural_language_query: str, budget: Optional[int] = None,
                               bedrooms: Optional[int] = None, user_id: Optional[int] = None,
                               override_location: Optional[str] = None,
                               user_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Enhanced semantic search with comprehensive filtering"""
        logger.info(f"🔍 SEARCH DEBUG:")
        logger.info(f" Original query: {natural_language_query}")
        logger.info(f" Budget: {budget}")
        logger.info(f" Bedrooms: {bedrooms}")
        logger.info(f" Override location: {override_location}")

        if not self.client or not self.client.is_connected():
            return {
                "status": "error",
                "message": "I'm sorry, I can't access the property database right now. Please try again later."
            }

        try:
            # Handle location override properly
            search_areas = None
            if override_location:
                search_areas = [override_location] if isinstance(override_location, str) else override_location
                logger.info(f" Using override location: {search_areas}")
            elif user_data and user_data.get('preferred_areas'):
                search_areas = user_data['preferred_areas']
                logger.info(f" Using session preferred_areas: {search_areas}")

            # Get comprehensive requirements from user data
            requirements = {}
            if user_data:
                requirements = {
                    'parking_required': user_data.get('parking_required'),
                    'garden_required': user_data.get('garden_required'),
                    'furnished_preference': user_data.get('furnished_preference'),
                    'pet_requirements': user_data.get('pet_requirements'),
                    'preferred_areas': search_areas
                }

            logger.info(f" Final requirements: {requirements}")

            # Enhance query with Leicester location mapping
            enhanced_query = DataFormatter.enhance_query_with_leicester_areas(natural_language_query, search_areas)
            logger.info(f" Enhanced query: {enhanced_query}")

            properties_collection = self.client.collections.get("Property")

            # Build filters using actual Weaviate field names
            filters = []
            if budget and budget > 0:
                filters.append(Filter.by_property("rent").less_or_equal(float(budget)))
            if bedrooms and bedrooms > 0:
                filters.append(Filter.by_property("bedrooms").equal(int(bedrooms)))

            combined_filter = wvc.query.Filter.all_of(filters) if filters else None
            logger.info(f" Weaviate filters: {combined_filter}")

            # Execute enhanced semantic search
            response = properties_collection.query.near_text(
                query=enhanced_query,
                limit=12,  # Get more results for better filtering
                filters=combined_filter,
                return_properties=[
                    "address", "rent", "bedrooms", "propertyType", "originalDescription",
                    "area", "hasGarden", "hasDrivewayParking", "petFriendly", "furnished",
                    "maxOccupants", "propertyId", "moveInDate", "closestTrainStation",
                    "enhancedDescription"
                ]
            )

            logger.info(f" Weaviate returned {len(response.objects)} properties")

            # Apply comprehensive post-filtering
            results = []
            for obj in response.objects:
                property_data = obj.properties

                # Log each property for debugging
                logger.info(f" Checking property: {property_data.get('address', 'Unknown')}, Area: {property_data.get('area', 'Unknown')}")

                # Apply comprehensive feature filtering
                if self._passes_comprehensive_feature_requirements(property_data, requirements):
                    results.append(property_data)
                    logger.info(f" ✅ Property passed filters")
                else:
                    logger.info(f" ❌ Property failed filters")

                if len(results) >= 6:  # Limit final results
                    break

            logger.info(f" Final filtered results: {len(results)} properties")

            if not results:
                return {
                    "status": "not_found",
                    "message": f"I couldn't find any properties matching your specific criteria in the requested area. Would you like me to search with more flexible requirements?",
                    "properties": []
                }

            logger.info(f"✅ Enhanced vector search found {len(results)} properties for user {user_id}")

            return {
                "status": "success",
                "properties": results,
                "count": len(results),
                "message": f"Great! I found {len(results)} properties that match your criteria perfectly. Here are your options:"
            }

        except Exception as e:
            logger.error(f"Weaviate search failed: {e}", exc_info=True)
            return {
                "status": "error",
                "message": "I'm having trouble searching properties right now. Please try again in a moment."
            }

    def _passes_comprehensive_feature_requirements(self, property_data: Dict[str, Any], 
                                                 requirements: Dict[str, Any]) -> bool:
        """Comprehensive feature filtering using actual Weaviate field names"""
        # Parking requirements - use actual "hasDrivewayParking" field
        if requirements.get('parking_required') is True:
            if not property_data.get('hasDrivewayParking', False):
                return False
        elif requirements.get('parking_required') is False:
            if property_data.get('hasDrivewayParking', False):
                return False

        # Garden requirements - use actual "hasGarden" field
        if requirements.get('garden_required') is True:
            if not property_data.get('hasGarden', False):
                return False
        elif requirements.get('garden_required') is False:
            if property_data.get('hasGarden', False):
                return False

        # Pet requirements - use actual "petFriendly" field
        pet_req = requirements.get('pet_requirements')
        if pet_req and 'no' in str(pet_req).lower():
            if property_data.get('petFriendly', False):
                return False
        elif pet_req and 'yes' in str(pet_req).lower():
            if not property_data.get('petFriendly', False):
                return False

        # Furnished preference - use actual "furnished" field
        if requirements.get('furnished_preference'):
            furnished_value = str(property_data.get('furnished', '')).lower()
            if requirements['furnished_preference'] == 'furnished':
                if 'furnished' not in furnished_value or 'unfurnished' in furnished_value:
                    return False
            elif requirements['furnished_preference'] == 'unfurnished':
                if 'unfurnished' not in furnished_value:
                    return False

        return True

    def get_property_details_from_weaviate(self, property_address: str) -> Dict[str, Any]:
        """Get comprehensive property details including full address for enhanced emails"""
        try:
            if self.client and self.client.is_connected():
                properties_collection = self.client.collections.get("Property")

                # Search for property by address
                response = properties_collection.query.near_text(
                    query=property_address,
                    limit=1,
                    return_properties=[
                        "address", "rent", "bedrooms", "propertyType",
                        "hasGarden", "hasDrivewayParking",
                        "petFriendly", "furnished", "area", "propertyId", "moveInDate",
                        "originalDescription", "enhancedDescription"
                    ]
                )

                if response.objects:
                    property_details = response.objects[0].properties

                    # Ensure we have the most detailed address available
                    detailed_address = (
                        property_details.get('address') or
                        property_address or
                        'Address details not available'
                    )

                    # Add the detailed address to the property details
                    property_details['detailed_address'] = detailed_address
                    property_details['full_location'] = f"{detailed_address}, Leicester"
                    return property_details

            # Fallback if Weaviate unavailable - but still include the passed address
            return {
                'detailed_address': property_address,
                'full_location': f"{property_address}, Leicester",
                'bedrooms': 'Contact us for details',
                'rent': 'Contact us for details',
                'propertyType': 'Contact us for details',
                'keyFeatures': 'Contact us for details'
            }

        except Exception as e:
            logger.error(f"Error getting property details: {e}")
            return {
                'detailed_address': property_address,
                'full_location': f"{property_address}, Leicester"
            }
