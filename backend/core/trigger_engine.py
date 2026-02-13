"""
Trigger Engine.
Resolves stop triggers against route context to determine exact locations.
"""

from typing import Tuple, List, Optional
from models.ai_schema import StopTrigger, TriggerType
from models.trip_models import RouteContext, Coordinates
from utils.units import convert_distance_to_meters, convert_time_to_seconds


class TriggerResolutionError(Exception):
    """Raised when a trigger cannot be resolved."""
    pass


class TriggerEngine:
    """
    Engine for resolving triggers against route context.
    
    Supports all trigger types:
    - time_after_start
    - time_after_last_stop
    - distance_after_start
    - distance_after_last_stop
    - periodic_time
    - periodic_distance
    """
    
    def __init__(self, route_context: RouteContext):
        """
        Initialize with a route context.
        
        Args:
            route_context: The route context to resolve triggers against
        """
        self.route_context = route_context
        self._last_stop_distance: float = 0.0
        self._last_stop_time: float = 0.0
    
    def reset_context(self):
        """Reset the last stop tracking."""
        self._last_stop_distance = 0.0
        self._last_stop_time = 0.0
    
    def update_last_stop(self, distance_meters: float, time_seconds: float):
        """
        Update the last stop position for relative triggers.
        
        Args:
            distance_meters: Distance of last stop from start
            time_seconds: Time elapsed at last stop
        """
        self._last_stop_distance = distance_meters
        self._last_stop_time = time_seconds
    
    def resolve_trigger(
        self, 
        trigger: StopTrigger
    ) -> Tuple[Coordinates, float, float]:
        """
        Resolve a trigger to exact coordinates on the route.
        
        Args:
            trigger: The trigger to resolve
            
        Returns:
            Tuple of (coordinates, distance_from_start, time_from_start)
            
        Raises:
            TriggerResolutionError: If trigger cannot be resolved
        """
        trigger_type = trigger.type
        
        # Convert value to standard units
        if trigger_type in [
            TriggerType.TIME_AFTER_START,
            TriggerType.TIME_AFTER_LAST_STOP,
            TriggerType.PERIODIC_TIME
        ]:
            value_seconds = convert_time_to_seconds(trigger.value, trigger.unit)
            return self._resolve_time_trigger(trigger_type, value_seconds)
        else:
            value_meters = convert_distance_to_meters(trigger.value, trigger.unit)
            return self._resolve_distance_trigger(trigger_type, value_meters)
    
    def _resolve_time_trigger(
        self, 
        trigger_type: TriggerType, 
        value_seconds: float
    ) -> Tuple[Coordinates, float, float]:
        """
        Resolve a time-based trigger.
        
        Args:
            trigger_type: Type of time trigger
            value_seconds: Time value in seconds
            
        Returns:
            Tuple of (coordinates, distance_from_start, time_from_start)
        """
        if trigger_type == TriggerType.TIME_AFTER_START:
            target_time = value_seconds
        elif trigger_type == TriggerType.TIME_AFTER_LAST_STOP:
            target_time = self._last_stop_time + value_seconds
        elif trigger_type == TriggerType.PERIODIC_TIME:
            # For periodic, find next occurrence after last stop
            target_time = self._last_stop_time + value_seconds
        else:
            raise TriggerResolutionError(f"Unknown time trigger type: {trigger_type}")
        
        # Validate target time is within route
        if target_time > self.route_context.total_duration_seconds:
            raise TriggerResolutionError(
                f"Trigger time {target_time}s exceeds route duration "
                f"{self.route_context.total_duration_seconds}s"
            )
        
        if target_time <= 0:
            raise TriggerResolutionError("Trigger time must be positive")
        
        # Get point at target time
        point = self.route_context.get_point_at_time(target_time)
        
        if point is None:
            raise TriggerResolutionError(
                f"Could not resolve point at time {target_time}s"
            )
        
        # Calculate corresponding distance
        # Find index closest to target time
        for i, cum_time in enumerate(self.route_context.cumulative_time):
            if cum_time >= target_time:
                distance = self.route_context.cumulative_distance[i]
                break
        else:
            distance = self.route_context.total_distance_meters
        
        return (
            Coordinates(latitude=point[0], longitude=point[1]),
            distance,
            target_time
        )
    
    def _resolve_distance_trigger(
        self,
        trigger_type: TriggerType,
        value_meters: float
    ) -> Tuple[Coordinates, float, float]:
        """
        Resolve a distance-based trigger.
        
        Args:
            trigger_type: Type of distance trigger
            value_meters: Distance value in meters
            
        Returns:
            Tuple of (coordinates, distance_from_start, time_from_start)
        """
        if trigger_type == TriggerType.DISTANCE_AFTER_START:
            target_distance = value_meters
        elif trigger_type == TriggerType.DISTANCE_AFTER_LAST_STOP:
            target_distance = self._last_stop_distance + value_meters
        elif trigger_type == TriggerType.PERIODIC_DISTANCE:
            # For periodic, find next occurrence after last stop
            target_distance = self._last_stop_distance + value_meters
        else:
            raise TriggerResolutionError(f"Unknown distance trigger type: {trigger_type}")
        
        # Validate target distance is within route
        if target_distance > self.route_context.total_distance_meters:
            raise TriggerResolutionError(
                f"Trigger distance {target_distance}m exceeds route distance "
                f"{self.route_context.total_distance_meters}m"
            )
        
        if target_distance <= 0:
            raise TriggerResolutionError("Trigger distance must be positive")
        
        # Get point at target distance
        point = self.route_context.get_point_at_distance(target_distance)
        
        if point is None:
            raise TriggerResolutionError(
                f"Could not resolve point at distance {target_distance}m"
            )
        
        # Calculate corresponding time
        for i, cum_dist in enumerate(self.route_context.cumulative_distance):
            if cum_dist >= target_distance:
                time = self.route_context.cumulative_time[i]
                break
        else:
            time = self.route_context.total_duration_seconds
        
        return (
            Coordinates(latitude=point[0], longitude=point[1]),
            target_distance,
            time
        )
    
    def resolve_periodic_triggers(
        self,
        trigger: StopTrigger
    ) -> List[Tuple[Coordinates, float, float]]:
        """
        Resolve all occurrences of a periodic trigger.
        
        Args:
            trigger: A periodic trigger
            
        Returns:
            List of (coordinates, distance, time) tuples for each occurrence
            
        Raises:
            TriggerResolutionError: If trigger type is not periodic
        """
        if trigger.type not in [TriggerType.PERIODIC_TIME, TriggerType.PERIODIC_DISTANCE]:
            raise TriggerResolutionError(
                f"Expected periodic trigger, got {trigger.type}"
            )
        
        results = []
        
        # Reset context for fresh calculation
        original_last_distance = self._last_stop_distance
        original_last_time = self._last_stop_time
        
        self.reset_context()
        
        try:
            while True:
                try:
                    coords, distance, time = self.resolve_trigger(trigger)
                    results.append((coords, distance, time))
                    
                    # Update last stop for next iteration
                    self.update_last_stop(distance, time)
                    
                except TriggerResolutionError:
                    # No more valid positions
                    break
                
                # Safety limit
                if len(results) > 100:
                    break
        finally:
            # Restore original context
            self._last_stop_distance = original_last_distance
            self._last_stop_time = original_last_time
        
        return results


def resolve_all_triggers(
    triggers: List[StopTrigger],
    route_context: RouteContext
) -> List[Tuple[int, Coordinates, float, float]]:
    """
    Resolve multiple triggers in sequence.
    
    Handles dependencies between triggers (e.g., time_after_last_stop).
    
    Args:
        triggers: List of triggers to resolve
        route_context: The route context
        
    Returns:
        List of (trigger_index, coordinates, distance, time) tuples
        
    Note:
        Triggers are resolved in order, updating context after each.
        Failed triggers are skipped with warnings logged.
    """
    engine = TriggerEngine(route_context)
    results = []
    
    for idx, trigger in enumerate(triggers):
        try:
            if trigger.type in [TriggerType.PERIODIC_TIME, TriggerType.PERIODIC_DISTANCE]:
                # Handle periodic triggers specially
                periodic_results = engine.resolve_periodic_triggers(trigger)
                for coords, distance, time in periodic_results:
                    results.append((idx, coords, distance, time))
                    engine.update_last_stop(distance, time)
            else:
                coords, distance, time = engine.resolve_trigger(trigger)
                results.append((idx, coords, distance, time))
                engine.update_last_stop(distance, time)
                
        except TriggerResolutionError as e:
            # Log warning but continue processing other triggers
            print(f"Warning: Failed to resolve trigger {idx}: {e}")
            continue
    
    # Sort results by distance from start
    results.sort(key=lambda x: x[2])
    
    return results
