"""
Trip Data Models.
Defines models for routes, places, and trip sessions.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum
import uuid


class Coordinates(BaseModel):
    """Geographic coordinates."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary for API calls."""
        return {"latitude": self.latitude, "longitude": self.longitude}
    
    def to_tuple(self) -> tuple:
        """Convert to (lat, lng) tuple."""
        return (self.latitude, self.longitude)


class Location(BaseModel):
    """A named location with coordinates."""
    name: Optional[str] = None
    address: Optional[str] = None
    coordinates: Coordinates
    place_id: Optional[str] = None


class TravelMode(str, Enum):
    """Supported travel modes."""
    DRIVE = "DRIVE"
    WALK = "WALK"
    BICYCLE = "BICYCLE"
    TRANSIT = "TRANSIT"


class RouteStep(BaseModel):
    """A single step in the route."""
    start_location: Coordinates
    end_location: Coordinates
    distance_meters: int
    duration_seconds: int
    polyline: str
    instructions: Optional[str] = None


class RouteContext(BaseModel):
    """
    Context for a decoded route with cumulative distance and time arrays.
    This is the core data structure for route-aware calculations.
    """
    # Decoded polyline points as list of (lat, lng) tuples
    points: List[tuple] = Field(
        default_factory=list,
        description="Decoded polyline points as (lat, lng) tuples"
    )
    
    # Cumulative distance at each point in meters
    cumulative_distance: List[float] = Field(
        default_factory=list,
        description="Cumulative distance in meters at each polyline point"
    )
    
    # Cumulative time at each point in seconds
    cumulative_time: List[float] = Field(
        default_factory=list,
        description="Cumulative time in seconds at each polyline point"
    )
    
    # Total route metrics
    total_distance_meters: float = 0
    total_duration_seconds: float = 0
    
    def get_point_at_distance(self, distance_meters: float) -> Optional[tuple]:
        """
        Get the coordinates at a specific cumulative distance.
        Uses linear interpolation between points.
        """
        if not self.cumulative_distance or distance_meters <= 0:
            return self.points[0] if self.points else None
        
        if distance_meters >= self.total_distance_meters:
            return self.points[-1] if self.points else None
        
        # Binary search for the segment
        for i, cum_dist in enumerate(self.cumulative_distance):
            if cum_dist >= distance_meters:
                if i == 0:
                    return self.points[0]
                
                # Linear interpolation
                prev_dist = self.cumulative_distance[i - 1]
                segment_dist = cum_dist - prev_dist
                
                if segment_dist == 0:
                    return self.points[i]
                
                ratio = (distance_meters - prev_dist) / segment_dist
                
                lat = self.points[i - 1][0] + ratio * (self.points[i][0] - self.points[i - 1][0])
                lng = self.points[i - 1][1] + ratio * (self.points[i][1] - self.points[i - 1][1])
                
                return (lat, lng)
        
        return self.points[-1]
    
    def get_point_at_time(self, time_seconds: float) -> Optional[tuple]:
        """
        Get the coordinates at a specific cumulative time.
        Uses linear interpolation between points.
        """
        if not self.cumulative_time or time_seconds <= 0:
            return self.points[0] if self.points else None
        
        if time_seconds >= self.total_duration_seconds:
            return self.points[-1] if self.points else None
        
        for i, cum_time in enumerate(self.cumulative_time):
            if cum_time >= time_seconds:
                if i == 0:
                    return self.points[0]
                
                prev_time = self.cumulative_time[i - 1]
                segment_time = cum_time - prev_time
                
                if segment_time == 0:
                    return self.points[i]
                
                ratio = (time_seconds - prev_time) / segment_time
                
                lat = self.points[i - 1][0] + ratio * (self.points[i][0] - self.points[i - 1][0])
                lng = self.points[i - 1][1] + ratio * (self.points[i][1] - self.points[i - 1][1])
                
                return (lat, lng)
        
        return self.points[-1]
    
    def get_index_at_distance(self, distance_meters: float) -> int:
        """Get the polyline index at a specific distance."""
        for i, cum_dist in enumerate(self.cumulative_distance):
            if cum_dist >= distance_meters:
                return i
        return len(self.points) - 1
    
    def get_distance_at_index(self, index: int) -> float:
        """Get cumulative distance at a specific polyline index."""
        if 0 <= index < len(self.cumulative_distance):
            return self.cumulative_distance[index]
        return self.total_distance_meters
    
    def get_time_at_index(self, index: int) -> float:
        """Get cumulative time at a specific polyline index."""
        if 0 <= index < len(self.cumulative_time):
            return self.cumulative_time[index]
        return self.total_duration_seconds


class BaseRoute(BaseModel):
    """Base route information from Google Routes API."""
    encoded_polyline: str
    steps: List[RouteStep] = Field(default_factory=list)
    total_distance_meters: int
    total_duration_seconds: int
    origin: Location
    destination: Location
    warnings: List[str] = Field(default_factory=list)


class PlaceDetails(BaseModel):
    """Details about a place from Google Places API."""
    place_id: str
    name: str
    coordinates: Coordinates
    address: Optional[str] = None
    rating: Optional[float] = None
    user_ratings_total: Optional[int] = None
    price_level: Optional[int] = None
    types: List[str] = Field(default_factory=list)
    is_open_now: Optional[bool] = None
    phone_number: Optional[str] = None
    website: Optional[str] = None
    photos: List[str] = Field(default_factory=list)
    
    # Calculated fields
    detour_distance_meters: Optional[float] = None
    detour_duration_seconds: Optional[float] = None


class PlannedStop(BaseModel):
    """A stop that has been planned on the route."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    category: str
    keywords: List[str] = Field(default_factory=list)
    trigger_point: Coordinates
    trigger_distance_meters: float
    trigger_time_seconds: float
    place: Optional[PlaceDetails] = None
    search_radius_meters: int = 5000
    alternatives: List[PlaceDetails] = Field(default_factory=list)


class TripSession(BaseModel):
    """
    A complete trip session with all planning information.
    """
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None
    
    # User input
    origin_text: str
    destination_text: str
    user_instructions: Optional[str] = None
    
    # Resolved locations
    origin: Optional[Location] = None
    destination: Optional[Location] = None
    
    # Route information
    base_route: Optional[BaseRoute] = None
    route_context: Optional[RouteContext] = None
    final_route: Optional[BaseRoute] = None
    
    # Planned stops
    planned_stops: List[PlannedStop] = Field(default_factory=list)
    
    # Status
    status: str = "pending"
    error_message: Optional[str] = None
    
    def add_stop(self, stop: PlannedStop):
        """Add a planned stop to the session."""
        self.planned_stops.append(stop)
        self.updated_at = datetime.utcnow()
    
    def get_waypoints(self) -> List[Coordinates]:
        """Get all waypoint coordinates for route rebuilding."""
        return [
            stop.place.coordinates 
            for stop in self.planned_stops 
            if stop.place is not None
        ]


class TripPlanRequest(BaseModel):
    """Request model for trip planning."""
    origin: str = Field(..., min_length=1, description="Starting location")
    destination: str = Field(..., min_length=1, description="Ending location")
    instructions: Optional[str] = Field(
        None, 
        description="Natural language driving instructions"
    )
    travel_mode: TravelMode = Field(
        default=TravelMode.DRIVE,
        description="Mode of travel"
    )


class TripPlanResponse(BaseModel):
    """Response model for trip planning."""
    session_id: str
    status: str
    origin: Location
    destination: Location
    base_route: Dict[str, Any]
    final_route: Optional[Dict[str, Any]] = None
    planned_stops: List[Dict[str, Any]] = Field(default_factory=list)
    total_distance_meters: int
    total_duration_seconds: int
    total_stops: int
    created_at: datetime
    warnings: List[str] = Field(default_factory=list)
