"""
Trip Manager.
Orchestrates the complete trip planning workflow.
"""

from typing import Optional, List
from datetime import datetime
import logging

from models.trip_models import (
    TripSession, TripPlanRequest, TripPlanResponse,
    PlannedStop, Coordinates, TravelMode
)
from models.ai_schema import ParsedIntent, StopIntent
from core.route_engine import route_engine, RouteEngineError
from core.polyline_utils import build_route_context
from core.trigger_engine import TriggerEngine, resolve_all_triggers, TriggerResolutionError
from core.place_ranker import PlaceRanker, get_best_place
from api.places import search_nearby_places, PlacesAPIError
from api.ai import parse_intent, IntentParsingException

logger = logging.getLogger(__name__)


class TripManagerError(Exception):
    """Custom exception for trip manager errors."""
    pass


class TripManager:
    """
    Main orchestrator for trip planning.
    
    Coordinates:
    1. Base route computation
    2. Intent parsing
    3. Trigger resolution
    4. Places search
    5. Place ranking
    6. Route rebuilding
    """
    
    def __init__(self):
        self._sessions: dict = {}
    
    def get_session(self, session_id: str) -> Optional[TripSession]:
        """Get a trip session by ID."""
        return self._sessions.get(session_id)
    
    def _save_session(self, session: TripSession):
        """Save a trip session."""
        self._sessions[session.id] = session
    
    async def plan_trip(
        self,
        request: TripPlanRequest
    ) -> TripSession:
        """
        Execute the complete trip planning workflow.
        
        Args:
            request: Trip planning request
            
        Returns:
            Complete TripSession with planned stops
            
        Raises:
            TripManagerError: If planning fails
        """
        # Initialize session
        session = TripSession(
            origin_text=request.origin,
            destination_text=request.destination,
            user_instructions=request.instructions,
            status="processing"
        )
        self._save_session(session)
        
        try:
            # Step 1: Compute base route
            session = await self._compute_base_route(session, request.travel_mode)
            
            # Step 2: Build route context
            session = self._build_route_context(session)
            
            # Step 3: Parse user intent (if instructions provided)
            parsed_intent = None
            if request.instructions:
                parsed_intent = await self._parse_user_intent(
                    request.instructions, 
                    session
                )
            
            # Step 4: Resolve triggers and find places
            if parsed_intent and parsed_intent.stops:
                session = await self._process_stops(session, parsed_intent)
            
            # Step 5: Rebuild route with waypoints (if stops added)
            if session.planned_stops:
                session = await self._rebuild_route(session, request.travel_mode)
            
            # Finalize
            session.status = "completed"
            session.updated_at = datetime.utcnow()
            self._save_session(session)
            
            return session
            
        except Exception as e:
            session.status = "failed"
            session.error_message = str(e)
            session.updated_at = datetime.utcnow()
            self._save_session(session)
            raise TripManagerError(f"Trip planning failed: {str(e)}")
    
    async def _compute_base_route(
        self,
        session: TripSession,
        travel_mode: TravelMode
    ) -> TripSession:
        """Compute the base route between origin and destination."""
        try:
            # Geocode and compute route
            origin = await route_engine.geocode_location(session.origin_text)
            destination = await route_engine.geocode_location(session.destination_text)
            
            base_route = await route_engine.compute_route(
                origin=origin,
                destination=destination,
                travel_mode=travel_mode
            )
            
            session.origin = origin
            session.destination = destination
            session.base_route = base_route
            
            return session
            
        except RouteEngineError as e:
            raise TripManagerError(f"Failed to compute base route: {str(e)}")
    
    def _build_route_context(self, session: TripSession) -> TripSession:
        """Build route context from base route."""
        if not session.base_route:
            raise TripManagerError("Base route not computed")
        
        route_context = build_route_context(
            encoded_polyline=session.base_route.encoded_polyline,
            total_distance_meters=session.base_route.total_distance_meters,
            total_duration_seconds=session.base_route.total_duration_seconds
        )
        
        session.route_context = route_context
        return session
    
    async def _parse_user_intent(
        self,
        instructions: str,
        session: TripSession
    ) -> ParsedIntent:
        """Parse user instructions into structured intent."""
        try:
            parsed = await parse_intent(instructions)
            return parsed
        except IntentParsingException as e:
            # Log warning but don't fail the trip
            print(f"Warning: Intent parsing failed: {e}")
            return ParsedIntent(stops=[], raw_text=instructions)
    
    async def _process_stops(
        self,
        session: TripSession,
        parsed_intent: ParsedIntent
    ) -> TripSession:
        """Process all stops from parsed intent."""
        if not session.route_context:
            raise TripManagerError("Route context not built")
        
        logger.info(f"Processing {len(parsed_intent.stops)} stop intents")
        logger.info(f"Route total distance: {session.route_context.total_distance_meters/1000:.1f} km")
        logger.info(f"Route total duration: {session.route_context.total_duration_seconds/3600:.1f} hours")
        logger.info(f"Route has {len(session.route_context.points)} polyline points")
        
        # Extract triggers
        triggers = [stop.trigger for stop in parsed_intent.stops]
        
        # Log each trigger
        for i, (stop, trigger) in enumerate(zip(parsed_intent.stops, triggers)):
            logger.info(f"Stop {i+1}: {stop.category} - trigger: {trigger.type.value} = {trigger.value} {trigger.unit}")
        
        # Resolve all triggers to coordinates on the route
        resolved = resolve_all_triggers(triggers, session.route_context)
        
        logger.info(f"Resolved {len(resolved)} trigger positions")
        
        # Create a mapping of resolved triggers to stop intents
        # resolved: List[(trigger_idx, coords, distance, time)]
        
        for trigger_idx, coords, distance, time in resolved:
            if trigger_idx >= len(parsed_intent.stops):
                continue
            
            stop_intent = parsed_intent.stops[trigger_idx]
            
            # Log the resolved coordinates
            logger.info(f"Stop '{stop_intent.category}' resolved to: "
                       f"lat={coords.latitude:.6f}, lng={coords.longitude:.6f} "
                       f"at {distance/1000:.1f}km / {time/3600:.2f}h from start")
            
            # Search for places at these coordinates
            candidates = await self._search_places(
                location=coords,
                category=stop_intent.category,
                keywords=stop_intent.keywords,
                session=session
            )
            
            logger.info(f"Found {len(candidates)} candidate places for '{stop_intent.category}'")
            
            # Rank and select best place
            best_place = None
            alternatives = []
            
            if candidates:
                ranker = PlaceRanker(session.route_context)
                ranked = ranker.rank_places(candidates, coords)
                
                if ranked:
                    best_place = ranked[0]
                    alternatives = ranked[1:5]  # Keep top 4 alternatives
                    logger.info(f"Selected best place: {best_place.name} "
                               f"(rating: {best_place.rating}, open: {best_place.is_open_now})")
            else:
                logger.warning(f"No places found for '{stop_intent.category}' "
                              f"near ({coords.latitude:.6f}, {coords.longitude:.6f})")
            
            # Create planned stop
            planned_stop = PlannedStop(
                category=stop_intent.category,
                keywords=stop_intent.keywords,
                trigger_point=coords,
                trigger_distance_meters=distance,
                trigger_time_seconds=time,
                place=best_place,
                alternatives=alternatives
            )
            
            session.add_stop(planned_stop)
        
        logger.info(f"Total planned stops: {len(session.planned_stops)}")
        return session
    
    async def _search_places(
        self,
        location: Coordinates,
        category: str,
        keywords: List[str],
        session: TripSession
    ) -> list:
        """Search for places near a location."""
        try:
            # Validate coordinates
            if not (-90 <= location.latitude <= 90 and -180 <= location.longitude <= 180):
                logger.error(f"Invalid coordinates: lat={location.latitude}, lng={location.longitude}")
                return []
            
            # Build search keywords
            search_keywords = [category] + keywords
            
            logger.info(f"Searching for places: keywords={search_keywords} "
                       f"at ({location.latitude:.6f}, {location.longitude:.6f})")
            
            # Try with increasing radius until we find results
            search_radii = [5000, 10000, 20000, 30000, 50000]
            
            for radius in search_radii:
                logger.info(f"Trying radius: {radius}m")
                
                candidates = await search_nearby_places(
                    latitude=location.latitude,
                    longitude=location.longitude,
                    keywords=search_keywords,
                    radius_meters=radius
                )
                
                if candidates:
                    logger.info(f"Found {len(candidates)} places with radius {radius}m")
                    return candidates
            
            # No results found even with largest radius
            logger.warning(f"No places found for '{category}' near "
                          f"({location.latitude:.6f}, {location.longitude:.6f}) "
                          f"with max radius {search_radii[-1]}m")
            return []
            
        except PlacesAPIError as e:
            logger.error(f"Places search failed: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in places search: {e}")
            return []
    
    async def _rebuild_route(
        self,
        session: TripSession,
        travel_mode: TravelMode
    ) -> TripSession:
        """Rebuild route with planned stops as waypoints."""
        if not session.origin or not session.destination:
            raise TripManagerError("Origin or destination not set")
        
        # Get waypoints from planned stops
        # Use place coordinates if available, otherwise use trigger point
        waypoints = []
        for stop in session.planned_stops:
            if stop.place is not None:
                waypoints.append(stop.place.coordinates)
            else:
                # Use trigger point as waypoint even if no place was found
                waypoints.append(stop.trigger_point)
        
        if not waypoints:
            # No waypoints at all, keep base route
            session.final_route = session.base_route
            return session
        
        try:
            final_route = await route_engine.rebuild_route_with_waypoints(
                origin=session.origin,
                destination=session.destination,
                waypoints=waypoints,
                travel_mode=travel_mode
            )
            
            session.final_route = final_route
            return session
            
        except RouteEngineError as e:
            # Fall back to base route
            print(f"Warning: Failed to rebuild route: {e}")
            session.final_route = session.base_route
            return session
    
    def build_response(self, session: TripSession) -> TripPlanResponse:
        """Build API response from session."""
        route_to_use = session.final_route or session.base_route
        
        # Build stop summaries with complete place details
        stops_data = []
        for stop in session.planned_stops:
            stop_data = {
                "id": stop.id,
                "category": stop.category,
                "keywords": stop.keywords,
                "trigger_point": {
                    "latitude": stop.trigger_point.latitude,
                    "longitude": stop.trigger_point.longitude
                },
                "trigger_distance_meters": stop.trigger_distance_meters,
                "trigger_time_seconds": stop.trigger_time_seconds,
                "place": None,
                "alternatives_count": len(stop.alternatives),
                "alternatives": []
            }
            
            if stop.place:
                stop_data["place"] = {
                    "place_id": stop.place.place_id,
                    "name": stop.place.name,
                    "address": stop.place.address,
                    "coordinates": {
                        "latitude": stop.place.coordinates.latitude,
                        "longitude": stop.place.coordinates.longitude
                    },
                    "rating": stop.place.rating,
                    "user_ratings_total": stop.place.user_ratings_total,
                    "price_level": stop.place.price_level,
                    "types": stop.place.types,
                    "is_open_now": stop.place.is_open_now,
                    "phone_number": stop.place.phone_number,
                    "website": stop.place.website,
                    "photos": stop.place.photos,
                    "detour_distance_meters": stop.place.detour_distance_meters,
                    "detour_duration_seconds": stop.place.detour_duration_seconds
                }
            
            # Include alternative places with full details
            for alt in stop.alternatives[:3]:  # Top 3 alternatives
                stop_data["alternatives"].append({
                    "place_id": alt.place_id,
                    "name": alt.name,
                    "address": alt.address,
                    "coordinates": {
                        "latitude": alt.coordinates.latitude,
                        "longitude": alt.coordinates.longitude
                    },
                    "rating": alt.rating,
                    "user_ratings_total": alt.user_ratings_total,
                    "is_open_now": alt.is_open_now,
                    "detour_distance_meters": alt.detour_distance_meters
                })
            
            stops_data.append(stop_data)
        
        return TripPlanResponse(
            session_id=session.id,
            status=session.status,
            origin=session.origin,
            destination=session.destination,
            base_route={
                "encoded_polyline": session.base_route.encoded_polyline,
                "total_distance_meters": session.base_route.total_distance_meters,
                "total_duration_seconds": session.base_route.total_duration_seconds
            } if session.base_route else {},
            final_route={
                "encoded_polyline": route_to_use.encoded_polyline,
                "total_distance_meters": route_to_use.total_distance_meters,
                "total_duration_seconds": route_to_use.total_duration_seconds
            } if route_to_use else None,
            planned_stops=stops_data,
            total_distance_meters=route_to_use.total_distance_meters if route_to_use else 0,
            total_duration_seconds=route_to_use.total_duration_seconds if route_to_use else 0,
            total_stops=len(session.planned_stops),
            created_at=session.created_at,
            warnings=route_to_use.warnings if route_to_use else []
        )


# Singleton instance
trip_manager = TripManager()
