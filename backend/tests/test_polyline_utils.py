"""
Unit Tests for Polyline Utilities.
Tests polyline decoding and route context building.
"""

import pytest
from core.polyline_utils import (
    decode_polyline,
    calculate_segment_distance,
    build_cumulative_arrays,
    build_route_context,
    find_nearest_point_on_route,
    calculate_detour_distance,
    interpolate_point_on_segment,
    get_route_segment
)
from models.trip_models import RouteContext


# Test: Polyline Decoding

class TestDecodePolyline:
    """Tests for polyline decoding."""
    
    def test_decode_simple_polyline(self):
        """Should decode a simple polyline correctly."""
        # Encoded polyline from Google (simplified example)
        encoded = "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
        
        points = decode_polyline(encoded)
        
        assert len(points) > 0
        assert all(isinstance(p, tuple) for p in points)
        assert all(len(p) == 2 for p in points)
    
    def test_empty_polyline_raises_error(self):
        """Should raise error for empty polyline."""
        with pytest.raises(ValueError):
            decode_polyline("")
    
    def test_invalid_polyline_handles_gracefully(self):
        """Invalid polyline should either raise or return empty result."""
        # Some invalid strings may not raise, just return unexpected results
        # The key is that it doesn't crash
        try:
            result = decode_polyline("!!!invalid!!!")
            # If it doesn't raise, it should return something
            assert result is not None
        except ValueError:
            # Expected behavior for truly invalid input
            pass


# Test: Segment Distance Calculation

class TestCalculateSegmentDistance:
    """Tests for geodesic distance calculation."""
    
    def test_same_point_zero_distance(self):
        """Same point should have zero distance."""
        point = (40.7128, -74.0060)
        
        distance = calculate_segment_distance(point, point)
        
        assert distance == 0.0
    
    def test_known_distance(self):
        """Test with known approximate distance."""
        # New York to Los Angeles is roughly 3940 km
        new_york = (40.7128, -74.0060)
        los_angeles = (34.0522, -118.2437)
        
        distance = calculate_segment_distance(new_york, los_angeles)
        
        # Allow 5% error
        assert 3700000 < distance < 4200000  # in meters
    
    def test_short_distance(self):
        """Test short distance calculation."""
        point1 = (40.7128, -74.0060)
        point2 = (40.7138, -74.0050)  # Very close
        
        distance = calculate_segment_distance(point1, point2)
        
        # Should be roughly 130m
        assert 100 < distance < 200


# Test: Cumulative Arrays

class TestBuildCumulativeArrays:
    """Tests for cumulative distance and time arrays."""
    
    def test_empty_points(self):
        """Empty points should return empty arrays."""
        cum_dist, cum_time = build_cumulative_arrays([], 3600, 100000)
        
        assert cum_dist == []
        assert cum_time == []
    
    def test_single_point(self):
        """Single point should have zero cumulative values."""
        points = [(40.0, -74.0)]
        
        cum_dist, cum_time = build_cumulative_arrays(points, 3600, 100000)
        
        assert cum_dist == [0.0]
        assert cum_time == [0.0]
    
    def test_cumulative_distance_increasing(self):
        """Cumulative distances should be monotonically increasing."""
        points = [
            (40.0, -74.0),
            (40.1, -74.0),
            (40.2, -74.0),
            (40.3, -74.0)
        ]
        
        cum_dist, _ = build_cumulative_arrays(points, 3600, 50000)
        
        for i in range(1, len(cum_dist)):
            assert cum_dist[i] >= cum_dist[i - 1]
    
    def test_final_values_match_totals(self):
        """Final cumulative values should match provided totals."""
        points = [
            (40.0, -74.0),
            (40.1, -74.0),
            (40.2, -74.0)
        ]
        total_distance = 100000
        total_duration = 3600
        
        cum_dist, cum_time = build_cumulative_arrays(
            points, total_duration, total_distance
        )
        
        # Final distance should be scaled to match
        assert abs(cum_dist[-1] - total_distance) < 1.0
        # Final time should match
        assert abs(cum_time[-1] - total_duration) < 1.0


# Test: Route Context Building

class TestBuildRouteContext:
    """Tests for building route context from polyline."""
    
    def test_build_context(self):
        """Should build valid route context."""
        # Simple polyline
        encoded = "_p~iF~ps|U_ulLnnqC"
        
        context = build_route_context(
            encoded_polyline=encoded,
            total_distance_meters=50000,
            total_duration_seconds=1800
        )
        
        assert isinstance(context, RouteContext)
        assert len(context.points) > 0
        assert len(context.cumulative_distance) == len(context.points)
        assert len(context.cumulative_time) == len(context.points)
        assert context.total_distance_meters == 50000
        assert context.total_duration_seconds == 1800


# Test: Point at Distance/Time

@pytest.fixture
def sample_context():
    """Create a sample route context."""
    points = [
        (40.0, -74.0),
        (40.1, -74.0),
        (40.2, -74.0),
        (40.3, -74.0),
        (40.4, -74.0)
    ]
    
    return RouteContext(
        points=points,
        cumulative_distance=[0, 25000, 50000, 75000, 100000],
        cumulative_time=[0, 900, 1800, 2700, 3600],
        total_distance_meters=100000,
        total_duration_seconds=3600
    )


class TestGetPointAtDistance:
    """Tests for getting point at specific distance."""
    
    def test_point_at_start(self, sample_context):
        """Point at 0 should be start."""
        point = sample_context.get_point_at_distance(0)
        
        assert point == (40.0, -74.0)
    
    def test_point_at_end(self, sample_context):
        """Point at total distance should be end."""
        point = sample_context.get_point_at_distance(100000)
        
        assert point == (40.4, -74.0)
    
    def test_point_at_midpoint(self, sample_context):
        """Point at midpoint should interpolate correctly."""
        point = sample_context.get_point_at_distance(50000)
        
        assert abs(point[0] - 40.2) < 0.01
    
    def test_point_beyond_route(self, sample_context):
        """Point beyond route should return end."""
        point = sample_context.get_point_at_distance(150000)
        
        assert point == (40.4, -74.0)


class TestGetPointAtTime:
    """Tests for getting point at specific time."""
    
    def test_point_at_start(self, sample_context):
        """Point at 0 should be start."""
        point = sample_context.get_point_at_time(0)
        
        assert point == (40.0, -74.0)
    
    def test_point_at_end(self, sample_context):
        """Point at total time should be end."""
        point = sample_context.get_point_at_time(3600)
        
        assert point == (40.4, -74.0)


# Test: Nearest Point on Route

class TestFindNearestPointOnRoute:
    """Tests for finding nearest point on route."""
    
    def test_point_on_route(self, sample_context):
        """Point on route should return exact index."""
        target = (40.2, -74.0)
        
        index, distance = find_nearest_point_on_route(target, sample_context)
        
        assert index == 2
        assert distance < 1  # Very close
    
    def test_point_near_route(self, sample_context):
        """Point near route should find closest."""
        target = (40.15, -74.01)
        
        index, distance = find_nearest_point_on_route(target, sample_context)
        
        assert index in [1, 2]  # Should be near one of these
        assert distance < 10000  # Within 10km


# Test: Detour Calculation

class TestCalculateDetourDistance:
    """Tests for calculating detour distance."""
    
    def test_detour_from_route(self, sample_context):
        """Should calculate round-trip detour."""
        detour_point = (40.25, -74.1)  # Off route
        
        detour = calculate_detour_distance(
            sample_context,
            detour_point,
            route_index=2
        )
        
        # Should be positive round-trip distance
        assert detour > 0
    
    def test_invalid_index(self, sample_context):
        """Invalid index should return infinity."""
        detour = calculate_detour_distance(
            sample_context,
            (40.0, -74.0),
            route_index=-1
        )
        
        assert detour == float('inf')


# Test: Interpolation

class TestInterpolatePoint:
    """Tests for point interpolation."""
    
    def test_ratio_zero(self):
        """Ratio 0 should return first point."""
        p1 = (40.0, -74.0)
        p2 = (41.0, -73.0)
        
        result = interpolate_point_on_segment(p1, p2, 0.0)
        
        assert result == p1
    
    def test_ratio_one(self):
        """Ratio 1 should return second point."""
        p1 = (40.0, -74.0)
        p2 = (41.0, -73.0)
        
        result = interpolate_point_on_segment(p1, p2, 1.0)
        
        assert result == p2
    
    def test_ratio_half(self):
        """Ratio 0.5 should return midpoint."""
        p1 = (40.0, -74.0)
        p2 = (42.0, -72.0)
        
        result = interpolate_point_on_segment(p1, p2, 0.5)
        
        assert abs(result[0] - 41.0) < 0.001
        assert abs(result[1] - (-73.0)) < 0.001


# Test: Route Segment

class TestGetRouteSegment:
    """Tests for extracting route segments."""
    
    def test_full_segment(self, sample_context):
        """Getting full route segment."""
        segment = get_route_segment(sample_context, 0, 100000)
        
        assert len(segment) >= 2
    
    def test_partial_segment(self, sample_context):
        """Getting partial segment."""
        segment = get_route_segment(sample_context, 25000, 75000)
        
        assert len(segment) >= 2
    
    def test_invalid_range(self, sample_context):
        """Invalid range should return empty."""
        segment = get_route_segment(sample_context, 75000, 25000)
        
        assert segment == []
