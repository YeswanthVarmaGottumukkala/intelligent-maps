"""
Polyline Utilities.
Functions for decoding Google polylines and building route context.
"""

import polyline
from typing import List, Tuple
from geopy.distance import geodesic
import numpy as np

from models.trip_models import RouteContext


def decode_polyline(encoded: str) -> List[Tuple[float, float]]:
    """
    Decode a Google encoded polyline string.
    
    Args:
        encoded: Google encoded polyline string
        
    Returns:
        List of (latitude, longitude) tuples
        
    Raises:
        ValueError: If polyline decoding fails
    """
    if not encoded:
        raise ValueError("Empty polyline string provided")
    
    try:
        # polyline library returns [(lat, lng), ...]
        decoded = polyline.decode(encoded)
        return decoded
    except Exception as e:
        raise ValueError(f"Failed to decode polyline: {str(e)}")


def calculate_segment_distance(
    point1: Tuple[float, float], 
    point2: Tuple[float, float]
) -> float:
    """
    Calculate the geodesic distance between two points in meters.
    
    Args:
        point1: First point as (lat, lng)
        point2: Second point as (lat, lng)
        
    Returns:
        Distance in meters
    """
    return geodesic(point1, point2).meters


def build_cumulative_arrays(
    points: List[Tuple[float, float]],
    total_duration_seconds: float,
    total_distance_meters: float
) -> Tuple[List[float], List[float]]:
    """
    Build cumulative distance and time arrays from polyline points.
    
    Assumes uniform speed distribution across the route.
    Time is interpolated based on distance proportion.
    
    Args:
        points: List of (lat, lng) points from decoded polyline
        total_duration_seconds: Total route duration from API
        total_distance_meters: Total route distance from API
        
    Returns:
        Tuple of (cumulative_distance, cumulative_time) arrays
    """
    if not points:
        return [], []
    
    n = len(points)
    cumulative_distance = [0.0] * n
    
    # Calculate cumulative distances
    for i in range(1, n):
        segment_dist = calculate_segment_distance(points[i-1], points[i])
        cumulative_distance[i] = cumulative_distance[i-1] + segment_dist
    
    # The polyline distance might differ slightly from API distance
    # Scale to match the API's total distance
    polyline_total = cumulative_distance[-1] if cumulative_distance else 0
    
    if polyline_total > 0:
        scale_factor = total_distance_meters / polyline_total
        cumulative_distance = [d * scale_factor for d in cumulative_distance]
    
    # Calculate cumulative time proportionally
    # Time at each point = (distance / total_distance) * total_time
    if total_distance_meters > 0:
        cumulative_time = [
            (d / total_distance_meters) * total_duration_seconds 
            for d in cumulative_distance
        ]
    else:
        cumulative_time = [0.0] * n
    
    return cumulative_distance, cumulative_time


def build_route_context(
    encoded_polyline: str,
    total_distance_meters: float,
    total_duration_seconds: float
) -> RouteContext:
    """
    Build a complete route context from an encoded polyline.
    
    This is the main function for creating route-aware context
    that supports distance and time-based calculations.
    
    Args:
        encoded_polyline: Google encoded polyline string
        total_distance_meters: Total route distance from API
        total_duration_seconds: Total route duration from API
        
    Returns:
        RouteContext with decoded points and cumulative arrays
        
    Raises:
        ValueError: If polyline decoding fails
    """
    # Decode the polyline
    points = decode_polyline(encoded_polyline)
    
    # Build cumulative arrays
    cumulative_distance, cumulative_time = build_cumulative_arrays(
        points, total_duration_seconds, total_distance_meters
    )
    
    return RouteContext(
        points=points,
        cumulative_distance=cumulative_distance,
        cumulative_time=cumulative_time,
        total_distance_meters=total_distance_meters,
        total_duration_seconds=total_duration_seconds
    )


def find_nearest_point_on_route(
    target: Tuple[float, float],
    route_context: RouteContext,
    search_radius_meters: float = 50000
) -> Tuple[int, float]:
    """
    Find the nearest point on the route to a target location.
    
    Args:
        target: Target point as (lat, lng)
        route_context: The route context to search
        search_radius_meters: Maximum search radius
        
    Returns:
        Tuple of (index on route, distance in meters)
        Returns (-1, inf) if no point found within radius
    """
    min_distance = float('inf')
    nearest_index = -1
    
    for i, point in enumerate(route_context.points):
        distance = calculate_segment_distance(target, point)
        if distance < min_distance and distance <= search_radius_meters:
            min_distance = distance
            nearest_index = i
    
    return nearest_index, min_distance


def calculate_detour_distance(
    route_context: RouteContext,
    detour_point: Tuple[float, float],
    route_index: int
) -> float:
    """
    Calculate the detour distance from a point on the route.
    
    Args:
        route_context: The route context
        detour_point: The detour destination (lat, lng)
        route_index: Index on the route where detour starts
        
    Returns:
        Round-trip detour distance in meters
    """
    if route_index < 0 or route_index >= len(route_context.points):
        return float('inf')
    
    route_point = route_context.points[route_index]
    one_way = calculate_segment_distance(route_point, detour_point)
    
    # Round trip detour
    return one_way * 2


def interpolate_point_on_segment(
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    ratio: float
) -> Tuple[float, float]:
    """
    Interpolate a point between two coordinates.
    
    Args:
        p1: Start point (lat, lng)
        p2: End point (lat, lng)
        ratio: Interpolation ratio (0.0 = p1, 1.0 = p2)
        
    Returns:
        Interpolated point as (lat, lng)
    """
    ratio = max(0.0, min(1.0, ratio))
    
    lat = p1[0] + ratio * (p2[0] - p1[0])
    lng = p1[1] + ratio * (p2[1] - p1[1])
    
    return (lat, lng)


def get_route_segment(
    route_context: RouteContext,
    start_distance: float,
    end_distance: float
) -> List[Tuple[float, float]]:
    """
    Extract a segment of the route between two distances.
    
    Args:
        route_context: The route context
        start_distance: Start distance in meters
        end_distance: End distance in meters
        
    Returns:
        List of points in the segment
    """
    if start_distance >= end_distance:
        return []
    
    segment_points = []
    
    # Find start point
    start_point = route_context.get_point_at_distance(start_distance)
    if start_point:
        segment_points.append(start_point)
    
    # Add intermediate points
    for i, cum_dist in enumerate(route_context.cumulative_distance):
        if start_distance < cum_dist < end_distance:
            segment_points.append(route_context.points[i])
    
    # Find end point
    end_point = route_context.get_point_at_distance(end_distance)
    if end_point:
        segment_points.append(end_point)
    
    return segment_points
