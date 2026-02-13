"""
Routes API Module.
FastAPI endpoints for route operations.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List

from core.route_engine import route_engine, RouteEngineError
from core.polyline_utils import build_route_context
from models.trip_models import TravelMode, Coordinates


router = APIRouter(prefix="/routes", tags=["routes"])


class RouteRequest(BaseModel):
    """Request body for route computation."""
    origin: str = Field(..., min_length=1, description="Origin address or location")
    destination: str = Field(..., min_length=1, description="Destination address or location")
    travel_mode: Optional[str] = Field(default="DRIVE", description="Travel mode")
    waypoints: Optional[List[dict]] = Field(default=None, description="Optional waypoints")


class RouteResponse(BaseModel):
    """Response for route computation."""
    success: bool
    origin: dict
    destination: dict
    route: dict
    context: Optional[dict] = None


class GeocodeRequest(BaseModel):
    """Request body for geocoding."""
    address: str = Field(..., min_length=1, description="Address to geocode")


class GeocodeResponse(BaseModel):
    """Response for geocoding."""
    success: bool
    location: dict


@router.post("/compute", response_model=RouteResponse)
async def compute_route(request: RouteRequest):
    """
    Compute a route between origin and destination.
    
    Returns the encoded polyline, distance, duration, and route context.
    """
    try:
        # Parse travel mode
        try:
            travel_mode = TravelMode(request.travel_mode.upper())
        except ValueError:
            travel_mode = TravelMode.DRIVE
        
        # Geocode locations
        origin = await route_engine.geocode_location(request.origin)
        destination = await route_engine.geocode_location(request.destination)
        
        # Parse waypoints if provided
        waypoints = None
        if request.waypoints:
            waypoints = [
                Coordinates(latitude=wp["latitude"], longitude=wp["longitude"])
                for wp in request.waypoints
            ]
        
        # Compute route
        route = await route_engine.compute_route(
            origin=origin,
            destination=destination,
            waypoints=waypoints,
            travel_mode=travel_mode
        )
        
        # Build route context
        context = build_route_context(
            encoded_polyline=route.encoded_polyline,
            total_distance_meters=route.total_distance_meters,
            total_duration_seconds=route.total_duration_seconds
        )
        
        return RouteResponse(
            success=True,
            origin={
                "name": origin.name,
                "address": origin.address,
                "coordinates": {
                    "latitude": origin.coordinates.latitude,
                    "longitude": origin.coordinates.longitude
                }
            },
            destination={
                "name": destination.name,
                "address": destination.address,
                "coordinates": {
                    "latitude": destination.coordinates.latitude,
                    "longitude": destination.coordinates.longitude
                }
            },
            route={
                "encoded_polyline": route.encoded_polyline,
                "total_distance_meters": route.total_distance_meters,
                "total_duration_seconds": route.total_duration_seconds,
                "steps_count": len(route.steps),
                "warnings": route.warnings
            },
            context={
                "points_count": len(context.points),
                "total_distance_meters": context.total_distance_meters,
                "total_duration_seconds": context.total_duration_seconds
            }
        )
        
    except RouteEngineError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.post("/geocode", response_model=GeocodeResponse)
async def geocode_address(request: GeocodeRequest):
    """
    Geocode an address to coordinates.
    """
    try:
        location = await route_engine.geocode_location(request.address)
        
        return GeocodeResponse(
            success=True,
            location={
                "name": location.name,
                "address": location.address,
                "place_id": location.place_id,
                "coordinates": {
                    "latitude": location.coordinates.latitude,
                    "longitude": location.coordinates.longitude
                }
            }
        )
        
    except RouteEngineError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.get("/health")
async def health_check():
    """Health check endpoint for routes service."""
    return {"status": "healthy", "service": "routes"}
