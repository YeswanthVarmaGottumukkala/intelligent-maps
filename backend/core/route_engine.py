"""
Route Engine.
Handles interactions with Google Routes API.
"""

import httpx
from typing import Optional, List, Dict, Any

from config import get_settings
from models.trip_models import (
    BaseRoute, Location, Coordinates, RouteStep, TravelMode
)
from utils.cache import cached, route_cache


settings = get_settings()


class RouteEngineError(Exception):
    """Custom exception for route engine errors."""
    pass


class RouteEngine:
    """
    Engine for computing routes using Google Routes API.
    """
    
    def __init__(self):
        self.api_url = settings.google_routes_api_url
        self.api_key = settings.google_maps_api_key
        self.geocoding_url = settings.google_geocoding_api_url
    
    async def geocode_location(self, address: str) -> Location:
        """
        Convert an address string to coordinates using Geocoding API.
        
        Args:
            address: Address string to geocode
            
        Returns:
            Location object with coordinates
            
        Raises:
            RouteEngineError: If geocoding fails
        """
        # Check cache first
        cache_key = f"geocode:{address.lower().strip()}"
        cached_result = route_cache.get(cache_key)
        if cached_result:
            return cached_result
        
        params = {
            "address": address,
            "key": self.api_key
        }
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(self.geocoding_url, params=params)
                response.raise_for_status()
                data = response.json()
            except httpx.HTTPError as e:
                raise RouteEngineError(f"Geocoding request failed: {str(e)}")
        
        if data.get("status") != "OK" or not data.get("results"):
            error_msg = data.get("error_message", "No results found")
            raise RouteEngineError(f"Geocoding failed for '{address}': {error_msg}")
        
        result = data["results"][0]
        geometry = result["geometry"]["location"]
        
        location = Location(
            name=result.get("formatted_address"),
            address=result.get("formatted_address"),
            coordinates=Coordinates(
                latitude=geometry["lat"],
                longitude=geometry["lng"]
            ),
            place_id=result.get("place_id")
        )
        
        # Cache the result
        route_cache.set(cache_key, location, ttl=86400)  # 24 hours
        
        return location
    
    async def compute_route(
        self,
        origin: Location,
        destination: Location,
        waypoints: Optional[List[Coordinates]] = None,
        travel_mode: TravelMode = TravelMode.DRIVE,
        optimize_waypoints: bool = False
    ) -> BaseRoute:
        """
        Compute a route using Google Routes API.
        
        Args:
            origin: Starting location
            destination: Ending location
            waypoints: Optional list of waypoint coordinates
            travel_mode: Mode of travel
            optimize_waypoints: Whether to optimize waypoint order
            
        Returns:
            BaseRoute object with route details
            
        Raises:
            RouteEngineError: If route computation fails
        """
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": (
                "routes.distanceMeters,"
                "routes.duration,"
                "routes.polyline.encodedPolyline,"
                "routes.legs.distanceMeters,"
                "routes.legs.duration,"
                "routes.legs.startLocation,"
                "routes.legs.endLocation,"
                "routes.legs.steps.distanceMeters,"
                "routes.legs.steps.staticDuration,"
                "routes.legs.steps.polyline.encodedPolyline,"
                "routes.legs.steps.startLocation,"
                "routes.legs.steps.endLocation,"
                "routes.warnings"
            )
        }
        
        body = {
            "origin": {
                "location": {
                    "latLng": origin.coordinates.to_dict()
                }
            },
            "destination": {
                "location": {
                    "latLng": destination.coordinates.to_dict()
                }
            },
            "travelMode": travel_mode.value,
            "routingPreference": settings.route_preference,
            "computeAlternativeRoutes": False,
            "languageCode": "en-US",
            "units": "METRIC"
        }
        
        # Add waypoints if provided
        if waypoints:
            body["intermediates"] = [
                {"location": {"latLng": wp.to_dict()}}
                for wp in waypoints
            ]
            if optimize_waypoints:
                body["optimizeWaypointOrder"] = True
        
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    self.api_url,
                    headers=headers,
                    json=body,
                    timeout=30.0
                )
                response.raise_for_status()
                data = response.json()
            except httpx.HTTPError as e:
                raise RouteEngineError(f"Routes API request failed: {str(e)}")
        
        if not data.get("routes"):
            raise RouteEngineError("No routes found between origin and destination")
        
        route_data = data["routes"][0]
        
        # Parse steps from all legs
        steps = []
        for leg in route_data.get("legs", []):
            for step in leg.get("steps", []):
                steps.append(RouteStep(
                    start_location=Coordinates(
                        latitude=step["startLocation"]["latLng"]["latitude"],
                        longitude=step["startLocation"]["latLng"]["longitude"]
                    ),
                    end_location=Coordinates(
                        latitude=step["endLocation"]["latLng"]["latitude"],
                        longitude=step["endLocation"]["latLng"]["longitude"]
                    ),
                    distance_meters=step.get("distanceMeters", 0),
                    duration_seconds=self._parse_duration(step.get("staticDuration", "0s")),
                    polyline=step.get("polyline", {}).get("encodedPolyline", "")
                ))
        
        # Parse duration string (e.g., "3600s" -> 3600)
        total_duration = self._parse_duration(route_data.get("duration", "0s"))
        
        return BaseRoute(
            encoded_polyline=route_data.get("polyline", {}).get("encodedPolyline", ""),
            steps=steps,
            total_distance_meters=route_data.get("distanceMeters", 0),
            total_duration_seconds=total_duration,
            origin=origin,
            destination=destination,
            warnings=route_data.get("warnings", [])
        )
    
    def _parse_duration(self, duration_str: str) -> int:
        """Parse duration string like '3600s' to seconds."""
        if isinstance(duration_str, (int, float)):
            return int(duration_str)
        
        duration_str = str(duration_str).strip()
        if duration_str.endswith('s'):
            try:
                return int(float(duration_str[:-1]))
            except ValueError:
                return 0
        
        try:
            return int(float(duration_str))
        except ValueError:
            return 0
    
    async def compute_base_route(
        self,
        origin_text: str,
        destination_text: str,
        travel_mode: TravelMode = TravelMode.DRIVE
    ) -> BaseRoute:
        """
        Compute a route from origin and destination text.
        
        This is a convenience method that geocodes addresses first.
        
        Args:
            origin_text: Origin address string
            destination_text: Destination address string
            travel_mode: Mode of travel
            
        Returns:
            BaseRoute object with route details
        """
        # Geocode both locations
        origin = await self.geocode_location(origin_text)
        destination = await self.geocode_location(destination_text)
        
        # Compute route
        return await self.compute_route(origin, destination, travel_mode=travel_mode)
    
    async def rebuild_route_with_waypoints(
        self,
        origin: Location,
        destination: Location,
        waypoints: List[Coordinates],
        travel_mode: TravelMode = TravelMode.DRIVE
    ) -> BaseRoute:
        """
        Rebuild a route with waypoints inserted.
        
        Args:
            origin: Starting location
            destination: Ending location
            waypoints: List of waypoint coordinates (in order)
            travel_mode: Mode of travel
            
        Returns:
            BaseRoute with waypoints included
        """
        return await self.compute_route(
            origin=origin,
            destination=destination,
            waypoints=waypoints,
            travel_mode=travel_mode,
            optimize_waypoints=False  # Maintain user-specified order
        )


# Singleton instance
route_engine = RouteEngine()
