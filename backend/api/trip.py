"""
Trip API Module.
FastAPI endpoints for trip planning operations.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Any
import logging

logger = logging.getLogger(__name__)

from core.trip_manager import trip_manager, TripManagerError
from models.trip_models import TripPlanRequest, TripPlanResponse, TravelMode
from api.ai import parse_intent, validate_intent, IntentParsingException


router = APIRouter(prefix="/trip", tags=["trip"])


class PlanTripRequest(BaseModel):
    """Request body for trip planning."""
    origin: str = Field(..., min_length=1, description="Starting location")
    destination: str = Field(..., min_length=1, description="Ending location")
    instructions: Optional[str] = Field(
        None,
        description="Natural language instructions for stops"
    )
    travel_mode: str = Field(default="DRIVE", description="Travel mode")


class PlanTripResponse(BaseModel):
    """Response for trip planning."""
    success: bool
    session_id: str
    status: str
    origin: dict
    destination: dict
    base_route: dict
    final_route: Optional[dict] = None
    planned_stops: List[dict]
    total_distance_meters: int
    total_duration_seconds: int
    total_stops: int
    warnings: List[str] = []


class ParseIntentRequest(BaseModel):
    """Request body for intent parsing only."""
    text: str = Field(..., min_length=1, description="Natural language instructions")


class ParseIntentResponse(BaseModel):
    """Response for intent parsing."""
    success: bool
    stops: List[dict]
    raw_text: str
    confidence_score: Optional[float] = None
    warnings: List[str] = []


class SessionResponse(BaseModel):
    """Response for session retrieval."""
    success: bool
    session: Optional[dict] = None
    error: Optional[str] = None


@router.post("/plan", response_model=PlanTripResponse)
async def plan_trip(request: PlanTripRequest):
    """
    Plan a complete trip with intelligent stops.
    
    This is the main endpoint that:
    1. Computes the base route
    2. Parses natural language instructions
    3. Resolves stop triggers
    4. Searches for places
    5. Rebuilds the route with waypoints
    """
    try:
        # Parse travel mode
        try:
            travel_mode = TravelMode(request.travel_mode.upper())
        except ValueError:
            travel_mode = TravelMode.DRIVE
        
        # Create plan request
        plan_request = TripPlanRequest(
            origin=request.origin,
            destination=request.destination,
            instructions=request.instructions,
            travel_mode=travel_mode
        )
        
        # Execute planning
        session = await trip_manager.plan_trip(plan_request)
        
        # Build response
        response_data = trip_manager.build_response(session)
        
        return PlanTripResponse(
            success=True,
            session_id=response_data.session_id,
            status=response_data.status,
            origin={
                "name": response_data.origin.name,
                "address": response_data.origin.address,
                "coordinates": {
                    "latitude": response_data.origin.coordinates.latitude,
                    "longitude": response_data.origin.coordinates.longitude
                }
            },
            destination={
                "name": response_data.destination.name,
                "address": response_data.destination.address,
                "coordinates": {
                    "latitude": response_data.destination.coordinates.latitude,
                    "longitude": response_data.destination.coordinates.longitude
                }
            },
            base_route=response_data.base_route,
            final_route=response_data.final_route,
            planned_stops=response_data.planned_stops,
            total_distance_meters=response_data.total_distance_meters,
            total_duration_seconds=response_data.total_duration_seconds,
            total_stops=response_data.total_stops,
            warnings=response_data.warnings
        )
        
    except TripManagerError as e:
        logger.error(f"Trip planning failed (400): {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Trip planning failed (500): {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.post("/parse-intent", response_model=ParseIntentResponse)
async def parse_trip_intent(request: ParseIntentRequest):
    """
    Parse natural language instructions without planning a trip.
    
    Useful for previewing what stops will be extracted from instructions.
    """
    try:
        # Parse intent
        parsed = await parse_intent(request.text)
        
        # Validate
        warnings = await validate_intent(parsed)
        
        # Convert stops to dict
        stops = []
        for stop in parsed.stops:
            stops.append({
                "category": stop.category,
                "keywords": stop.keywords,
                "trigger": {
                    "type": stop.trigger.type.value,
                    "value": stop.trigger.value,
                    "unit": stop.trigger.unit
                }
            })
        
        return ParseIntentResponse(
            success=True,
            stops=stops,
            raw_text=parsed.raw_text or request.text,
            confidence_score=parsed.confidence_score,
            warnings=warnings
        )
        
    except IntentParsingException as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.get("/session/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """
    Get details of a trip planning session.
    """
    session = trip_manager.get_session(session_id)
    
    if session is None:
        return SessionResponse(
            success=False,
            session=None,
            error=f"Session {session_id} not found"
        )
    
    return SessionResponse(
        success=True,
        session={
            "id": session.id,
            "status": session.status,
            "origin_text": session.origin_text,
            "destination_text": session.destination_text,
            "instructions": session.user_instructions,
            "stops_count": len(session.planned_stops),
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat() if session.updated_at else None,
            "error_message": session.error_message
        }
    )


@router.get("/health")
async def health_check():
    """Health check endpoint for trip service."""
    return {"status": "healthy", "service": "trip"}


@router.get("/llm-status")
async def llm_status():
    """
    Check the status of configured LLM providers.
    
    Returns health status of both Ollama and OpenAI providers.
    """
    from llm.router import check_providers_health, get_llm_client
    from config import get_settings
    
    settings = get_settings()
    health = await check_providers_health()
    
    return {
        "default_provider": settings.default_llm,
        "providers": {
            "ollama": {
                "healthy": health.get("ollama", False),
                "url": settings.ollama_base_url,
                "model": settings.ollama_model
            },
            "openai": {
                "healthy": health.get("openai", False),
                "model": settings.openai_model,
                "configured": bool(settings.openai_api_key)
            }
        },
        "recommendation": (
            "All providers are healthy" if all(health.values())
            else "Some providers are unavailable, fallback will be used"
        )
    }


class DebugRouteRequest(BaseModel):
    """Request for debugging route coordinates."""
    origin: str
    destination: str
    sample_distances_km: List[float] = [100, 200, 300, 400, 500]


@router.post("/debug-route")
async def debug_route(request: DebugRouteRequest):
    """
    Debug endpoint to verify coordinate extraction from route polyline.
    
    Returns sampled coordinates at specified distances along the route.
    Useful for verifying that the polyline decoding and coordinate
    extraction are working correctly before Places API is called.
    """
    from core.route_engine import route_engine
    from core.polyline_utils import build_route_context
    
    try:
        # Geocode locations
        origin = await route_engine.geocode_location(request.origin)
        destination = await route_engine.geocode_location(request.destination)
        
        # Compute route
        base_route = await route_engine.compute_route(origin, destination)
        
        # Build route context
        route_context = build_route_context(
            encoded_polyline=base_route.encoded_polyline,
            total_distance_meters=base_route.total_distance_meters,
            total_duration_seconds=base_route.total_duration_seconds
        )
        
        # Sample coordinates at specified distances
        sampled_points = []
        for dist_km in request.sample_distances_km:
            dist_m = dist_km * 1000
            if dist_m <= route_context.total_distance_meters:
                point = route_context.get_point_at_distance(dist_m)
                if point:
                    sampled_points.append({
                        "distance_km": dist_km,
                        "latitude": point[0],
                        "longitude": point[1],
                        "valid": True
                    })
                else:
                    sampled_points.append({
                        "distance_km": dist_km,
                        "latitude": None,
                        "longitude": None,
                        "valid": False,
                        "error": "Could not extract point"
                    })
            else:
                sampled_points.append({
                    "distance_km": dist_km,
                    "latitude": None,
                    "longitude": None,
                    "valid": False,
                    "error": f"Distance exceeds route length ({route_context.total_distance_meters/1000:.1f} km)"
                })
        
        return {
            "success": True,
            "origin": {
                "name": origin.name,
                "coordinates": {
                    "latitude": origin.coordinates.latitude,
                    "longitude": origin.coordinates.longitude
                }
            },
            "destination": {
                "name": destination.name,
                "coordinates": {
                    "latitude": destination.coordinates.latitude,
                    "longitude": destination.coordinates.longitude
                }
            },
            "route": {
                "total_distance_km": route_context.total_distance_meters / 1000,
                "total_duration_hours": route_context.total_duration_seconds / 3600,
                "polyline_points_count": len(route_context.points),
                "first_point": route_context.points[0] if route_context.points else None,
                "last_point": route_context.points[-1] if route_context.points else None
            },
            "sampled_coordinates": sampled_points
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
