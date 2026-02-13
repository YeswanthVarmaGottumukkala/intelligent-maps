"""
Integration/System Tests for Trip Planning.
Tests the complete trip planning workflow with mocked APIs.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import Response

from core.trip_manager import TripManager, TripManagerError
from models.trip_models import TripPlanRequest, TravelMode


# Mock API Responses

MOCK_GEOCODE_RESPONSE = {
    "status": "OK",
    "results": [{
        "formatted_address": "123 Test St, Test City, TC 12345",
        "geometry": {
            "location": {
                "lat": 40.7128,
                "lng": -74.0060
            }
        },
        "place_id": "test_place_id"
    }]
}

MOCK_ROUTES_RESPONSE = {
    "routes": [{
        "distanceMeters": 100000,
        "duration": "3600s",
        "polyline": {
            "encodedPolyline": "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
        },
        "legs": [{
            "distanceMeters": 100000,
            "duration": "3600s",
            "startLocation": {
                "latLng": {"latitude": 40.7128, "longitude": -74.0060}
            },
            "endLocation": {
                "latLng": {"latitude": 41.8781, "longitude": -87.6298}
            },
            "steps": [{
                "distanceMeters": 50000,
                "staticDuration": "1800s",
                "startLocation": {
                    "latLng": {"latitude": 40.7128, "longitude": -74.0060}
                },
                "endLocation": {
                    "latLng": {"latitude": 41.3, "longitude": -80.0}
                },
                "polyline": {"encodedPolyline": "_p~iF~ps|U"}
            }]
        }],
        "warnings": []
    }]
}

MOCK_PLACES_RESPONSE = {
    "places": [{
        "id": "place_123",
        "displayName": {"text": "Test Coffee Shop"},
        "formattedAddress": "456 Coffee Lane",
        "location": {
            "latitude": 40.9,
            "longitude": -75.0
        },
        "rating": 4.5,
        "userRatingCount": 150,
        "types": ["cafe", "coffee_shop"],
        "currentOpeningHours": {"openNow": True}
    }]
}

MOCK_INTENT_RESPONSE = {
    "stops": [{
        "category": "coffee_shop",
        "keywords": ["starbucks"],
        "trigger": {
            "type": "time_after_start",
            "value": 30,
            "unit": "minutes"
        }
    }]
}


@pytest.fixture
def trip_manager():
    """Create a fresh trip manager for each test."""
    return TripManager()


@pytest.fixture
def mock_http_client():
    """Create a mock httpx client."""
    mock_client = AsyncMock()
    
    async def mock_get(*args, **kwargs):
        response = MagicMock(spec=Response)
        response.json.return_value = MOCK_GEOCODE_RESPONSE
        response.raise_for_status = MagicMock()
        return response
    
    async def mock_post(*args, **kwargs):
        url = args[0] if args else kwargs.get('url', '')
        response = MagicMock(spec=Response)
        response.raise_for_status = MagicMock()
        
        if 'routes' in url:
            response.json.return_value = MOCK_ROUTES_RESPONSE
        elif 'places' in url:
            response.json.return_value = MOCK_PLACES_RESPONSE
        else:
            response.json.return_value = {}
        
        return response
    
    mock_client.get = mock_get
    mock_client.post = mock_post
    
    return mock_client


class TestTripManagerBasics:
    """Basic tests for TripManager."""
    
    def test_create_manager(self, trip_manager):
        """Should create a trip manager instance."""
        assert trip_manager is not None
    
    def test_get_nonexistent_session(self, trip_manager):
        """Getting nonexistent session should return None."""
        session = trip_manager.get_session("nonexistent")
        assert session is None


class TestIntentParsing:
    """Tests for intent parsing integration."""
    
    @pytest.mark.asyncio
    async def test_parse_simple_instruction(self):
        """Should parse simple instruction."""
        from api.ai import parse_intent, IntentParsingException
        
        with patch('api.ai.get_openai_client') as mock_client:
            # Mock OpenAI response
            mock_response = MagicMock()
            mock_response.choices = [MagicMock()]
            mock_response.choices[0].message.content = '''{"stops": [{"category": "coffee_shop", "keywords": [], "trigger": {"type": "time_after_start", "value": 30, "unit": "minutes"}}]}'''
            mock_response.choices[0].finish_reason = "stop"
            
            mock_client.return_value.chat.completions.create = AsyncMock(
                return_value=mock_response
            )
            
            result = await parse_intent("Stop for coffee after 30 minutes")
            
            assert len(result.stops) == 1
            assert result.stops[0].category == "coffee_shop"


class TestPlaceRanking:
    """Tests for place ranking logic."""
    
    def test_rank_empty_list(self):
        """Ranking empty list should return empty."""
        from core.place_ranker import PlaceRanker
        from models.trip_models import RouteContext, Coordinates
        
        context = RouteContext(
            points=[(40.0, -74.0), (41.0, -74.0)],
            cumulative_distance=[0, 100000],
            cumulative_time=[0, 3600],
            total_distance_meters=100000,
            total_duration_seconds=3600
        )
        
        ranker = PlaceRanker(context)
        result = ranker.rank_places(
            [], 
            Coordinates(latitude=40.5, longitude=-74.0)
        )
        
        assert result == []
    
    def test_rank_single_place(self):
        """Ranking single place should return it."""
        from core.place_ranker import PlaceRanker
        from models.trip_models import RouteContext, Coordinates, PlaceDetails
        
        context = RouteContext(
            points=[(40.0, -74.0), (41.0, -74.0)],
            cumulative_distance=[0, 100000],
            cumulative_time=[0, 3600],
            total_distance_meters=100000,
            total_duration_seconds=3600
        )
        
        place = PlaceDetails(
            place_id="test",
            name="Test Place",
            coordinates=Coordinates(latitude=40.5, longitude=-74.0),
            rating=4.5,
            is_open_now=True
        )
        
        ranker = PlaceRanker(context)
        result = ranker.rank_places(
            [place],
            Coordinates(latitude=40.5, longitude=-74.0)
        )
        
        assert len(result) == 1
        assert result[0].name == "Test Place"


class TestValidation:
    """Tests for request validation."""
    
    def test_valid_request(self):
        """Valid request should pass validation."""
        request = TripPlanRequest(
            origin="New York, NY",
            destination="Los Angeles, CA",
            instructions="Stop for coffee after 2 hours"
        )
        
        assert request.origin == "New York, NY"
        assert request.destination == "Los Angeles, CA"
    
    def test_empty_origin_fails(self):
        """Empty origin should fail validation."""
        with pytest.raises(Exception):
            TripPlanRequest(
                origin="",
                destination="Los Angeles, CA"
            )
    
    def test_empty_destination_fails(self):
        """Empty destination should fail validation."""
        with pytest.raises(Exception):
            TripPlanRequest(
                origin="New York, NY",
                destination=""
            )


class TestImpossibleRequests:
    """Tests for handling impossible/invalid requests."""
    
    @pytest.mark.asyncio
    async def test_trigger_exceeds_route(self):
        """Trigger beyond route should be handled gracefully."""
        from core.trigger_engine import resolve_all_triggers
        from models.ai_schema import StopTrigger, TriggerType
        from models.trip_models import RouteContext
        
        # Short route (10 km, 10 minutes)
        context = RouteContext(
            points=[(40.0, -74.0), (40.1, -74.0)],
            cumulative_distance=[0, 10000],
            cumulative_time=[0, 600],
            total_distance_meters=10000,
            total_duration_seconds=600
        )
        
        # Trigger at 100 km (impossible)
        triggers = [
            StopTrigger(
                type=TriggerType.DISTANCE_AFTER_START,
                value=100,
                unit="km"
            )
        ]
        
        results = resolve_all_triggers(triggers, context)
        
        # Should return empty (trigger skipped)
        assert len(results) == 0


class TestCaching:
    """Tests for caching functionality."""
    
    def test_cache_set_get(self):
        """Should store and retrieve from cache."""
        from utils.cache import TTLCache
        
        cache = TTLCache(ttl_seconds=60)
        cache.set("test_key", {"data": "test"})
        
        result = cache.get("test_key")
        
        assert result == {"data": "test"}
    
    def test_cache_miss(self):
        """Missing key should return None."""
        from utils.cache import TTLCache
        
        cache = TTLCache(ttl_seconds=60)
        
        result = cache.get("nonexistent")
        
        assert result is None
    
    def test_cache_delete(self):
        """Delete should remove entry."""
        from utils.cache import TTLCache
        
        cache = TTLCache(ttl_seconds=60)
        cache.set("test_key", "value")
        cache.delete("test_key")
        
        result = cache.get("test_key")
        
        assert result is None


class TestPlaceCategoryMapping:
    """Tests for place category to type mapping."""
    
    def test_coffee_category(self):
        """Coffee should map to cafe types."""
        from api.places import get_place_types_for_category
        
        types = get_place_types_for_category("coffee")
        
        assert "cafe" in types or "coffee_shop" in types
    
    def test_gas_category(self):
        """Gas should map to gas_station."""
        from api.places import get_place_types_for_category
        
        types = get_place_types_for_category("gas")
        
        assert "gas_station" in types
    
    def test_unknown_category(self):
        """Unknown category should default to POI."""
        from api.places import get_place_types_for_category
        
        types = get_place_types_for_category("random_unknown_category")
        
        assert "point_of_interest" in types or "establishment" in types
