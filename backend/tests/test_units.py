"""
Unit Tests for Unit Conversions.
Tests distance and time conversion utilities.
"""

import pytest
from utils.units import (
    convert_distance_to_meters,
    convert_meters_to_unit,
    convert_time_to_seconds,
    convert_seconds_to_unit,
    format_duration,
    format_distance
)


# Test: Distance to Meters

class TestConvertDistanceToMeters:
    """Tests for converting distances to meters."""
    
    def test_km_to_meters(self):
        """1 km should be 1000 meters."""
        result = convert_distance_to_meters(1, "km")
        assert result == 1000.0
    
    def test_miles_to_meters(self):
        """1 mile should be approximately 1609 meters."""
        result = convert_distance_to_meters(1, "miles")
        assert abs(result - 1609.344) < 0.001
    
    def test_meters_unchanged(self):
        """Meters should remain unchanged."""
        result = convert_distance_to_meters(500, "meters")
        assert result == 500.0
    
    def test_zero_distance(self):
        """Zero distance should return zero."""
        result = convert_distance_to_meters(0, "km")
        assert result == 0.0
    
    def test_invalid_unit_raises_error(self):
        """Invalid unit should raise ValueError."""
        with pytest.raises(ValueError):
            convert_distance_to_meters(100, "lightyears")


# Test: Meters to Unit

class TestConvertMetersToUnit:
    """Tests for converting meters to other units."""
    
    def test_meters_to_km(self):
        """1000 meters should be 1 km."""
        result = convert_meters_to_unit(1000, "km")
        assert result == 1.0
    
    def test_meters_to_miles(self):
        """1609.344 meters should be 1 mile."""
        result = convert_meters_to_unit(1609.344, "miles")
        assert abs(result - 1.0) < 0.001
    
    def test_meters_unchanged(self):
        """Meters should remain unchanged."""
        result = convert_meters_to_unit(500, "meters")
        assert result == 500.0


# Test: Time to Seconds

class TestConvertTimeToSeconds:
    """Tests for converting time to seconds."""
    
    def test_minutes_to_seconds(self):
        """1 minute should be 60 seconds."""
        result = convert_time_to_seconds(1, "minutes")
        assert result == 60.0
    
    def test_hours_to_seconds(self):
        """1 hour should be 3600 seconds."""
        result = convert_time_to_seconds(1, "hours")
        assert result == 3600.0
    
    def test_seconds_unchanged(self):
        """Seconds should remain unchanged."""
        result = convert_time_to_seconds(90, "seconds")
        assert result == 90.0
    
    def test_fractional_hours(self):
        """0.5 hours should be 1800 seconds."""
        result = convert_time_to_seconds(0.5, "hours")
        assert result == 1800.0
    
    def test_invalid_unit_raises_error(self):
        """Invalid unit should raise ValueError."""
        with pytest.raises(ValueError):
            convert_time_to_seconds(100, "days")


# Test: Seconds to Unit

class TestConvertSecondsToUnit:
    """Tests for converting seconds to other units."""
    
    def test_seconds_to_minutes(self):
        """60 seconds should be 1 minute."""
        result = convert_seconds_to_unit(60, "minutes")
        assert result == 1.0
    
    def test_seconds_to_hours(self):
        """3600 seconds should be 1 hour."""
        result = convert_seconds_to_unit(3600, "hours")
        assert result == 1.0
    
    def test_seconds_unchanged(self):
        """Seconds should remain unchanged."""
        result = convert_seconds_to_unit(90, "seconds")
        assert result == 90.0


# Test: Format Duration

class TestFormatDuration:
    """Tests for formatting durations."""
    
    def test_hours_and_minutes(self):
        """Should format as hours and minutes."""
        result = format_duration(5400)  # 1.5 hours
        assert result == "1h 30m"
    
    def test_only_hours(self):
        """Should format as hours only."""
        result = format_duration(7200)  # 2 hours
        assert result == "2h"
    
    def test_only_minutes(self):
        """Should format as minutes only."""
        result = format_duration(2700)  # 45 minutes
        assert result == "45m"
    
    def test_zero_duration(self):
        """Zero should format as 0m."""
        result = format_duration(0)
        assert result == "0m"
    
    def test_negative_duration(self):
        """Negative should format as 0m."""
        result = format_duration(-100)
        assert result == "0m"


# Test: Format Distance

class TestFormatDistance:
    """Tests for formatting distances."""
    
    def test_format_km(self):
        """Should format as km."""
        result = format_distance(50000)  # 50 km
        assert result == "50.0 km"
    
    def test_format_miles(self):
        """Should format as miles."""
        result = format_distance(80467.2, use_miles=True)  # 50 miles
        assert result == "50.0 mi"
    
    def test_decimal_precision(self):
        """Should show one decimal place."""
        result = format_distance(12345)
        assert result == "12.3 km"


# Test: Round-Trip Conversions

class TestRoundTripConversions:
    """Tests for round-trip conversions."""
    
    def test_distance_round_trip(self):
        """Converting and back should preserve value."""
        original = 42.5
        
        meters = convert_distance_to_meters(original, "km")
        back = convert_meters_to_unit(meters, "km")
        
        assert abs(original - back) < 0.001
    
    def test_time_round_trip(self):
        """Converting and back should preserve value."""
        original = 2.5
        
        seconds = convert_time_to_seconds(original, "hours")
        back = convert_seconds_to_unit(seconds, "hours")
        
        assert abs(original - back) < 0.001
