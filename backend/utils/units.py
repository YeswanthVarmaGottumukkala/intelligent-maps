"""
Unit Conversion Utilities.
Provides functions for converting between different units of measurement.
"""

from typing import Literal


# Conversion constants
METERS_PER_KM = 1000.0
METERS_PER_MILE = 1609.344
SECONDS_PER_MINUTE = 60.0
SECONDS_PER_HOUR = 3600.0


def convert_distance_to_meters(
    value: float, 
    unit: Literal["km", "miles", "meters"]
) -> float:
    """
    Convert a distance value to meters.
    
    Args:
        value: The distance value to convert
        unit: The unit of the input value
        
    Returns:
        Distance in meters
        
    Raises:
        ValueError: If unit is not recognized
    """
    if unit == "meters":
        return value
    elif unit == "km":
        return value * METERS_PER_KM
    elif unit == "miles":
        return value * METERS_PER_MILE
    else:
        raise ValueError(f"Unknown distance unit: {unit}")


def convert_meters_to_unit(
    meters: float, 
    unit: Literal["km", "miles", "meters"]
) -> float:
    """
    Convert meters to a specified unit.
    
    Args:
        meters: Distance in meters
        unit: Target unit
        
    Returns:
        Distance in the specified unit
    """
    if unit == "meters":
        return meters
    elif unit == "km":
        return meters / METERS_PER_KM
    elif unit == "miles":
        return meters / METERS_PER_MILE
    else:
        raise ValueError(f"Unknown distance unit: {unit}")


def convert_time_to_seconds(
    value: float, 
    unit: Literal["minutes", "hours", "seconds"]
) -> float:
    """
    Convert a time value to seconds.
    
    Args:
        value: The time value to convert
        unit: The unit of the input value
        
    Returns:
        Time in seconds
        
    Raises:
        ValueError: If unit is not recognized
    """
    if unit == "seconds":
        return value
    elif unit == "minutes":
        return value * SECONDS_PER_MINUTE
    elif unit == "hours":
        return value * SECONDS_PER_HOUR
    else:
        raise ValueError(f"Unknown time unit: {unit}")


def convert_seconds_to_unit(
    seconds: float, 
    unit: Literal["minutes", "hours", "seconds"]
) -> float:
    """
    Convert seconds to a specified unit.
    
    Args:
        seconds: Time in seconds
        unit: Target unit
        
    Returns:
        Time in the specified unit
    """
    if unit == "seconds":
        return seconds
    elif unit == "minutes":
        return seconds / SECONDS_PER_MINUTE
    elif unit == "hours":
        return seconds / SECONDS_PER_HOUR
    else:
        raise ValueError(f"Unknown time unit: {unit}")


def format_duration(seconds: float) -> str:
    """
    Format a duration in seconds to a human-readable string.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted string (e.g., "2h 30m", "45m", "5h")
    """
    if seconds < 0:
        return "0m"
    
    hours = int(seconds // SECONDS_PER_HOUR)
    remaining_seconds = seconds % SECONDS_PER_HOUR
    minutes = int(remaining_seconds // SECONDS_PER_MINUTE)
    
    if hours > 0 and minutes > 0:
        return f"{hours}h {minutes}m"
    elif hours > 0:
        return f"{hours}h"
    else:
        return f"{minutes}m"


def format_distance(meters: float, use_miles: bool = False) -> str:
    """
    Format a distance in meters to a human-readable string.
    
    Args:
        meters: Distance in meters
        use_miles: If True, format in miles; otherwise use km
        
    Returns:
        Formatted string (e.g., "150.5 km", "93.5 mi")
    """
    if use_miles:
        value = convert_meters_to_unit(meters, "miles")
        return f"{value:.1f} mi"
    else:
        value = convert_meters_to_unit(meters, "km")
        return f"{value:.1f} km"
