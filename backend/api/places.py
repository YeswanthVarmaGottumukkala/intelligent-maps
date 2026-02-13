"""
Places API Module.
Handles interactions with Google Places API v1 (New).
"""

import httpx
from typing import List, Optional, Dict, Any
import logging

from config import get_settings
from models.trip_models import PlaceDetails, Coordinates
from utils.cache import places_cache


settings = get_settings()
logger = logging.getLogger(__name__)


class PlacesAPIError(Exception):
    """Raised when Places API request fails."""
    pass


# Valid place types for Google Places API v1 (New)
# Reference: https://developers.google.com/maps/documentation/places/web-service/place-types
CATEGORY_TO_TYPES = {
    # Coffee & Cafe
    "coffee": ["cafe"],
    "coffee_shop": ["cafe"],
    "cafe": ["cafe"],
    "starbucks": ["cafe"],
    
    # Restaurants & Food
    "restaurant": ["restaurant"],
    "food": ["restaurant"],
    "lunch": ["restaurant"],
    "dinner": ["restaurant"],
    "breakfast": ["restaurant", "cafe", "bakery"],
    "fast_food": ["fast_food_restaurant"],
    "pizza": ["pizza_restaurant"],
    "burger": ["hamburger_restaurant"],
    "indian": ["indian_restaurant"],
    "chinese": ["chinese_restaurant"],
    "mexican": ["mexican_restaurant"],
    "italian": ["italian_restaurant"],
    "thai": ["thai_restaurant"],
    "japanese": ["japanese_restaurant"],
    "korean": ["korean_restaurant"],
    "vegetarian": ["vegetarian_restaurant"],
    "vegan": ["vegan_restaurant"],
    "seafood": ["seafood_restaurant"],
    "bakery": ["bakery"],
    
    # Gas & Fuel
    "gas": ["gas_station"],
    "gas_station": ["gas_station"],
    "fuel": ["gas_station"],
    "petrol": ["gas_station"],
    "diesel": ["gas_station"],
    
    # Rest & Parking
    "rest": ["rest_stop"],
    "rest_area": ["rest_stop"],
    "rest_stop": ["rest_stop"],
    "restroom": ["rest_stop", "gas_station"],
    "bathroom": ["rest_stop", "gas_station"],
    "parking": ["parking"],
    
    # Lodging
    "hotel": ["hotel"],
    "motel": ["motel"],
    "lodging": ["lodging"],
    "resort": ["resort_hotel"],
    
    # Health & Pharmacy
    "pharmacy": ["pharmacy"],
    "drugstore": ["pharmacy"],
    "hospital": ["hospital"],
    "doctor": ["doctor"],
    "medical": ["medical_lab"],
    
    # Shopping & Convenience
    "grocery": ["grocery_store", "supermarket"],
    "supermarket": ["supermarket"],
    "convenience": ["convenience_store"],
    "shopping": ["shopping_mall"],
    "store": ["store"],
    
    # Financial
    "atm": ["atm"],
    "bank": ["bank"],
    
    # EV Charging
    "ev_charging": ["electric_vehicle_charging_station"],
    "charging": ["electric_vehicle_charging_station"],
    "ev": ["electric_vehicle_charging_station"],
    
    # Attractions
    "attraction": ["tourist_attraction"],
    "museum": ["museum"],
    "park": ["park"],
    "zoo": ["zoo"],
    "aquarium": ["aquarium"],
}


def get_place_types_for_category(category: str) -> List[str]:
    """
    Convert a category string to Google Places API v1 types.
    
    Args:
        category: The category to convert
        
    Returns:
        List of valid Google Places type strings
    """
    category_lower = category.lower().strip().replace(" ", "_").replace("-", "_")
    
    # Direct match
    if category_lower in CATEGORY_TO_TYPES:
        return CATEGORY_TO_TYPES[category_lower]
    
    # Partial match
    for key, types in CATEGORY_TO_TYPES.items():
        if key in category_lower or category_lower in key:
            return types
    
    # Default - return empty list to trigger text search fallback
    logger.warning(f"Unknown category '{category}', will use text search")
    return []


def validate_coordinates(latitude: float, longitude: float) -> bool:
    """Validate that coordinates are within valid ranges."""
    return -90 <= latitude <= 90 and -180 <= longitude <= 180


async def search_nearby_places(
    latitude: float,
    longitude: float,
    keywords: List[str],
    radius_meters: int = 5000,
    max_results: int = 20
) -> List[PlaceDetails]:
    """
    Search for places near a location using Google Places Nearby Search.
    
    Args:
        latitude: Center latitude
        longitude: Center longitude
        keywords: List of search keywords/categories
        radius_meters: Search radius in meters (max 50000)
        max_results: Maximum number of results
        
    Returns:
        List of PlaceDetails for matching places
        
    Raises:
        PlacesAPIError: If the API request fails
    """
    # Validate coordinates
    if not validate_coordinates(latitude, longitude):
        logger.error(f"Invalid coordinates: lat={latitude}, lng={longitude}")
        return []
    
    # Ensure radius doesn't exceed API limit
    radius_meters = min(radius_meters, 50000)
    
    logger.info(f"Searching places near ({latitude:.6f}, {longitude:.6f}) with radius {radius_meters}m")
    logger.info(f"Keywords: {keywords}")
    
    # Build cache key
    cache_key = f"places:{latitude:.4f},{longitude:.4f}:{','.join(sorted(keywords))}:{radius_meters}"
    cached_result = places_cache.get(cache_key)
    if cached_result is not None:
        logger.info(f"Cache hit: {len(cached_result)} places")
        return cached_result
    
    # Determine place types from keywords
    included_types = []
    text_query_parts = []
    
    for keyword in keywords:
        types = get_place_types_for_category(keyword)
        if types:
            included_types.extend(types)
        else:
            text_query_parts.append(keyword)
    
    # Remove duplicates and limit to 5 types (API limit)
    included_types = list(set(included_types))[:5]
    
    logger.info(f"Resolved types: {included_types}")
    
    # If no valid types found, try text search
    if not included_types:
        logger.info("No valid types found, trying text search")
        return await _search_with_text_query(
            latitude, longitude, 
            " ".join(keywords), 
            radius_meters
        )
    
    # Build request body for Places API v1 Nearby Search
    body = {
        "includedTypes": included_types,
        "locationRestriction": {
            "circle": {
                "center": {
                    "latitude": latitude,
                    "longitude": longitude
                },
                "radius": float(radius_meters)
            }
        },
        "maxResultCount": min(max_results, 20)  # API limit is 20
    }
    
    # Required headers for Places API v1
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": settings.google_maps_api_key,
        "X-Goog-FieldMask": (
            "places.id,"
            "places.displayName,"
            "places.formattedAddress,"
            "places.location,"
            "places.rating,"
            "places.userRatingCount,"
            "places.priceLevel,"
            "places.types,"
            "places.regularOpeningHours,"
            "places.nationalPhoneNumber,"
            "places.websiteUri,"
            "places.photos"
        )
    }
    
    async with httpx.AsyncClient() as client:
        try:
            logger.info(f"Calling Places API: {settings.google_places_api_url}")
            logger.debug(f"Request body: {body}")
            
            response = await client.post(
                settings.google_places_api_url,
                headers=headers,
                json=body,
                timeout=30.0
            )
            
            logger.info(f"Places API response status: {response.status_code}")
            
            if response.status_code != 200:
                error_text = response.text
                logger.error(f"Places API error response: {error_text}")
                
                # If nearby search fails, try text search as fallback
                if text_query_parts or keywords:
                    logger.info("Trying text search as fallback")
                    return await _search_with_text_query(
                        latitude, longitude,
                        " ".join(keywords),
                        radius_meters
                    )
                return []
            
            data = response.json()
            logger.debug(f"Response data: {data}")
            
        except httpx.HTTPError as e:
            logger.error(f"Places API request failed: {str(e)}")
            # Try text search as fallback
            return await _search_with_text_query(
                latitude, longitude,
                " ".join(keywords),
                radius_meters
            )
    
    # Parse results
    places = []
    for place_data in data.get("places", []):
        try:
            place = _parse_place_data(place_data)
            if place:
                places.append(place)
        except Exception as e:
            logger.warning(f"Failed to parse place: {e}")
            continue
    
    logger.info(f"Found {len(places)} places")
    
    # If no results and we haven't tried text search yet, try it
    if not places and keywords:
        logger.info("No results from nearby search, trying text search")
        places = await _search_with_text_query(
            latitude, longitude,
            " ".join(keywords),
            radius_meters
        )
    
    # Cache the results
    if places:
        places_cache.set(cache_key, places)
    
    return places


async def _search_with_text_query(
    latitude: float,
    longitude: float,
    query: str,
    radius_meters: int = 10000
) -> List[PlaceDetails]:
    """
    Fallback search using text query with location bias.
    """
    if not query.strip():
        return []
    
    logger.info(f"Text search for '{query}' near ({latitude:.6f}, {longitude:.6f})")
    
    url = "https://places.googleapis.com/v1/places:searchText"
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": settings.google_maps_api_key,
        "X-Goog-FieldMask": (
            "places.id,"
            "places.displayName,"
            "places.formattedAddress,"
            "places.location,"
            "places.rating,"
            "places.userRatingCount,"
            "places.priceLevel,"
            "places.types,"
            "places.regularOpeningHours,"
            "places.nationalPhoneNumber,"
            "places.websiteUri"
        )
    }
    
    body = {
        "textQuery": query,
        "locationBias": {
            "circle": {
                "center": {
                    "latitude": latitude,
                    "longitude": longitude
                },
                "radius": float(min(radius_meters, 50000))
            }
        },
        "maxResultCount": 10
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, headers=headers, json=body, timeout=30.0)
            
            logger.info(f"Text search response status: {response.status_code}")
            
            if response.status_code != 200:
                logger.error(f"Text search error: {response.text}")
                return []
            
            data = response.json()
            
        except httpx.HTTPError as e:
            logger.error(f"Text search failed: {str(e)}")
            return []
    
    places = []
    for place_data in data.get("places", []):
        try:
            place = _parse_place_data(place_data)
            if place:
                places.append(place)
        except Exception as e:
            logger.warning(f"Failed to parse place: {e}")
            continue
    
    logger.info(f"Text search found {len(places)} places")
    return places


def _parse_place_data(place_data: Dict[str, Any]) -> Optional[PlaceDetails]:
    """
    Parse a place from Google Places API v1 response.
    """
    try:
        location = place_data.get("location", {})
        
        lat = location.get("latitude", 0)
        lng = location.get("longitude", 0)
        
        if lat == 0 and lng == 0:
            logger.warning("Place has no valid location")
            return None
        
        # Extract display name
        display_name = place_data.get("displayName", {})
        name = display_name.get("text", "Unknown Place") if isinstance(display_name, dict) else str(display_name)
        
        # Check open status from regularOpeningHours
        opening_hours = place_data.get("regularOpeningHours", {})
        is_open = opening_hours.get("openNow") if opening_hours else None
        
        # Extract photo references
        photos = []
        for photo in place_data.get("photos", [])[:3]:
            if "name" in photo:
                photos.append(photo["name"])
        
        # Parse price level (PRICE_LEVEL_INEXPENSIVE, etc.)
        price_level_str = place_data.get("priceLevel")
        price_level = None
        if price_level_str:
            price_map = {
                "PRICE_LEVEL_FREE": 0,
                "PRICE_LEVEL_INEXPENSIVE": 1,
                "PRICE_LEVEL_MODERATE": 2,
                "PRICE_LEVEL_EXPENSIVE": 3,
                "PRICE_LEVEL_VERY_EXPENSIVE": 4
            }
            price_level = price_map.get(price_level_str)
        
        return PlaceDetails(
            place_id=place_data.get("id", ""),
            name=name,
            coordinates=Coordinates(
                latitude=lat,
                longitude=lng
            ),
            address=place_data.get("formattedAddress"),
            rating=place_data.get("rating"),
            user_ratings_total=place_data.get("userRatingCount"),
            price_level=price_level,
            types=place_data.get("types", []),
            is_open_now=is_open,
            phone_number=place_data.get("nationalPhoneNumber"),
            website=place_data.get("websiteUri"),
            photos=photos
        )
    except Exception as e:
        logger.error(f"Error parsing place data: {e}")
        return None


async def get_place_details(place_id: str) -> Optional[PlaceDetails]:
    """
    Get detailed information about a specific place.
    """
    cache_key = f"place_detail:{place_id}"
    cached_result = places_cache.get(cache_key)
    if cached_result is not None:
        return cached_result
    
    url = f"https://places.googleapis.com/v1/places/{place_id}"
    
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": settings.google_maps_api_key,
        "X-Goog-FieldMask": (
            "id,"
            "displayName,"
            "formattedAddress,"
            "location,"
            "rating,"
            "userRatingCount,"
            "priceLevel,"
            "types,"
            "regularOpeningHours,"
            "nationalPhoneNumber,"
            "websiteUri,"
            "photos,"
            "reviews"
        )
    }
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as e:
            raise PlacesAPIError(f"Place details request failed: {str(e)}")
    
    place = _parse_place_data(data)
    
    if place:
        places_cache.set(cache_key, place, ttl=3600)
    
    return place


async def search_places_text(
    query: str,
    latitude: float,
    longitude: float,
    radius_meters: int = 5000
) -> List[PlaceDetails]:
    """
    Search for places using text query with location bias.
    Public wrapper for _search_with_text_query.
    """
    return await _search_with_text_query(latitude, longitude, query, radius_meters)
