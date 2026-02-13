"""
Unit Tests for Trigger Engine.
Tests trigger resolution against route context.
"""

import pytest
from core.trigger_engine import (
    TriggerEngine, TriggerResolutionError,
    resolve_all_triggers
)
from models.ai_schema import StopTrigger, TriggerType
from models.trip_models import RouteContext


# Fixtures

@pytest.fixture
def sample_route_context():
    """
    Create a sample route context for testing.
    
    Simulates a 100km route taking 1 hour (3600 seconds).
    Points are placed every 10km.
    """
    # 11 points along a straight line (0km, 10km, 20km, ... 100km)
    points = [
        (40.0, -74.0),   # 0km
        (40.1, -74.0),   # 10km
        (40.2, -74.0),   # 20km
        (40.3, -74.0),   # 30km
        (40.4, -74.0),   # 40km
        (40.5, -74.0),   # 50km
        (40.6, -74.0),   # 60km
        (40.7, -74.0),   # 70km
        (40.8, -74.0),   # 80km
        (40.9, -74.0),   # 90km
        (41.0, -74.0),   # 100km
    ]
    
    # Cumulative distances in meters
    cumulative_distance = [
        0.0, 10000.0, 20000.0, 30000.0, 40000.0,
        50000.0, 60000.0, 70000.0, 80000.0, 90000.0, 100000.0
    ]
    
    # Cumulative time in seconds (proportional to distance)
    cumulative_time = [
        0.0, 360.0, 720.0, 1080.0, 1440.0,
        1800.0, 2160.0, 2520.0, 2880.0, 3240.0, 3600.0
    ]
    
    return RouteContext(
        points=points,
        cumulative_distance=cumulative_distance,
        cumulative_time=cumulative_time,
        total_distance_meters=100000.0,  # 100km
        total_duration_seconds=3600.0     # 1 hour
    )


@pytest.fixture
def trigger_engine(sample_route_context):
    """Create a trigger engine with sample route context."""
    return TriggerEngine(sample_route_context)


# Test: Time After Start Triggers

class TestTimeAfterStartTrigger:
    """Tests for time_after_start trigger type."""
    
    def test_resolve_30_minutes(self, trigger_engine):
        """30 minutes after start should be at ~50km."""
        trigger = StopTrigger(
            type=TriggerType.TIME_AFTER_START,
            value=30,
            unit="minutes"
        )
        
        coords, distance, time = trigger_engine.resolve_trigger(trigger)
        
        # 30 minutes = 1800 seconds = 50% of route
        assert abs(time - 1800.0) < 1.0
        assert abs(distance - 50000.0) < 100.0
    
    def test_resolve_1_hour(self, trigger_engine):
        """1 hour after start should be at end."""
        trigger = StopTrigger(
            type=TriggerType.TIME_AFTER_START,
            value=1,
            unit="hours"
        )
        
        coords, distance, time = trigger_engine.resolve_trigger(trigger)
        
        # 1 hour = 3600 seconds = 100% of route
        assert abs(time - 3600.0) < 1.0
        assert abs(distance - 100000.0) < 100.0
    
    def test_exceeds_route_duration(self, trigger_engine):
        """Should raise error if time exceeds route duration."""
        trigger = StopTrigger(
            type=TriggerType.TIME_AFTER_START,
            value=2,
            unit="hours"
        )
        
        with pytest.raises(TriggerResolutionError):
            trigger_engine.resolve_trigger(trigger)


# Test: Distance After Start Triggers

class TestDistanceAfterStartTrigger:
    """Tests for distance_after_start trigger type."""
    
    def test_resolve_50km(self, trigger_engine):
        """50km after start should be at midpoint."""
        trigger = StopTrigger(
            type=TriggerType.DISTANCE_AFTER_START,
            value=50,
            unit="km"
        )
        
        coords, distance, time = trigger_engine.resolve_trigger(trigger)
        
        assert abs(distance - 50000.0) < 100.0
        assert abs(time - 1800.0) < 10.0
    
    def test_resolve_30_miles(self, trigger_engine):
        """30 miles ≈ 48.28km after start."""
        trigger = StopTrigger(
            type=TriggerType.DISTANCE_AFTER_START,
            value=30,
            unit="miles"
        )
        
        coords, distance, time = trigger_engine.resolve_trigger(trigger)
        
        # 30 miles ≈ 48280 meters
        assert abs(distance - 48280.0) < 100.0
    
    def test_exceeds_route_distance(self, trigger_engine):
        """Should raise error if distance exceeds route distance."""
        trigger = StopTrigger(
            type=TriggerType.DISTANCE_AFTER_START,
            value=150,
            unit="km"
        )
        
        with pytest.raises(TriggerResolutionError):
            trigger_engine.resolve_trigger(trigger)


# Test: Time After Last Stop Triggers

class TestTimeAfterLastStopTrigger:
    """Tests for time_after_last_stop trigger type."""
    
    def test_first_stop(self, trigger_engine):
        """First stop should resolve from origin."""
        trigger = StopTrigger(
            type=TriggerType.TIME_AFTER_LAST_STOP,
            value=15,
            unit="minutes"
        )
        
        coords, distance, time = trigger_engine.resolve_trigger(trigger)
        
        # First stop, last_stop at 0
        assert abs(time - 900.0) < 1.0  # 15 minutes = 900 seconds
    
    def test_second_stop_after_first(self, trigger_engine):
        """Second stop should resolve from first stop position."""
        # First stop at 15 minutes
        trigger1 = StopTrigger(
            type=TriggerType.TIME_AFTER_LAST_STOP,
            value=15,
            unit="minutes"
        )
        coords1, dist1, time1 = trigger_engine.resolve_trigger(trigger1)
        trigger_engine.update_last_stop(dist1, time1)
        
        # Second stop 10 minutes after first
        trigger2 = StopTrigger(
            type=TriggerType.TIME_AFTER_LAST_STOP,
            value=10,
            unit="minutes"
        )
        coords2, dist2, time2 = trigger_engine.resolve_trigger(trigger2)
        
        # Should be at 25 minutes total
        assert abs(time2 - 1500.0) < 10.0


# Test: Distance After Last Stop Triggers

class TestDistanceAfterLastStopTrigger:
    """Tests for distance_after_last_stop trigger type."""
    
    def test_first_stop(self, trigger_engine):
        """First stop should resolve from origin."""
        trigger = StopTrigger(
            type=TriggerType.DISTANCE_AFTER_LAST_STOP,
            value=25,
            unit="km"
        )
        
        coords, distance, time = trigger_engine.resolve_trigger(trigger)
        
        assert abs(distance - 25000.0) < 100.0
    
    def test_chained_stops(self, trigger_engine):
        """Chained stops should accumulate distance."""
        # First stop at 20km
        trigger1 = StopTrigger(
            type=TriggerType.DISTANCE_AFTER_LAST_STOP,
            value=20,
            unit="km"
        )
        coords1, dist1, time1 = trigger_engine.resolve_trigger(trigger1)
        trigger_engine.update_last_stop(dist1, time1)
        
        # Second stop 30km after first
        trigger2 = StopTrigger(
            type=TriggerType.DISTANCE_AFTER_LAST_STOP,
            value=30,
            unit="km"
        )
        coords2, dist2, time2 = trigger_engine.resolve_trigger(trigger2)
        
        # Should be at 50km total
        assert abs(dist2 - 50000.0) < 100.0


# Test: Periodic Triggers

class TestPeriodicTimeTrigger:
    """Tests for periodic_time trigger type."""
    
    def test_every_20_minutes(self, trigger_engine):
        """Every 20 minutes should generate 3 stops on 1hr route."""
        trigger = StopTrigger(
            type=TriggerType.PERIODIC_TIME,
            value=20,
            unit="minutes"
        )
        
        results = trigger_engine.resolve_periodic_triggers(trigger)
        
        # Should have stops at 20, 40, 60 minutes
        assert len(results) == 3
        
        # Verify times
        times = [r[2] for r in results]
        assert abs(times[0] - 1200.0) < 10.0  # 20 min
        assert abs(times[1] - 2400.0) < 10.0  # 40 min
        assert abs(times[2] - 3600.0) < 10.0  # 60 min


class TestPeriodicDistanceTrigger:
    """Tests for periodic_distance trigger type."""
    
    def test_every_30km(self, trigger_engine):
        """Every 30km should generate 3 stops on 100km route."""
        trigger = StopTrigger(
            type=TriggerType.PERIODIC_DISTANCE,
            value=30,
            unit="km"
        )
        
        results = trigger_engine.resolve_periodic_triggers(trigger)
        
        # Should have stops at 30, 60, 90 km
        assert len(results) == 3
        
        # Verify distances from results (index 1 is distance)
        distances = [r[1] for r in results]
        assert abs(distances[0] - 30000.0) < 100.0
        assert abs(distances[1] - 60000.0) < 100.0
        assert abs(distances[2] - 90000.0) < 100.0


# Test: Multiple Triggers Resolution

class TestResolveAllTriggers:
    """Tests for resolving multiple triggers at once."""
    
    def test_mixed_trigger_types(self, sample_route_context):
        """Should handle mixed trigger types correctly."""
        triggers = [
            StopTrigger(
                type=TriggerType.TIME_AFTER_START,
                value=15,
                unit="minutes"
            ),
            StopTrigger(
                type=TriggerType.DISTANCE_AFTER_START,
                value=50,
                unit="km"
            ),
            StopTrigger(
                type=TriggerType.TIME_AFTER_LAST_STOP,
                value=10,
                unit="minutes"
            )
        ]
        
        results = resolve_all_triggers(triggers, sample_route_context)
        
        # Should have 3 results
        assert len(results) == 3
        
        # Results should be sorted by distance
        distances = [r[2] for r in results]
        assert distances == sorted(distances)
    
    def test_invalid_trigger_skipped(self, sample_route_context):
        """Invalid triggers should be skipped, not fail."""
        triggers = [
            StopTrigger(
                type=TriggerType.TIME_AFTER_START,
                value=15,
                unit="minutes"
            ),
            StopTrigger(
                type=TriggerType.TIME_AFTER_START,
                value=10,
                unit="hours"  # Exceeds route
            )
        ]
        
        results = resolve_all_triggers(triggers, sample_route_context)
        
        # Only valid trigger should be included
        assert len(results) == 1


# Test: Edge Cases

class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""
    
    def test_very_small_value_resolves(self, trigger_engine):
        """Very small trigger value should resolve to near-start."""
        trigger = StopTrigger(
            type=TriggerType.TIME_AFTER_START,
            value=0.1,  # 6 seconds
            unit="minutes"
        )
        
        coords, distance, time = trigger_engine.resolve_trigger(trigger)
        # Should resolve to a point very close to start
        assert time < 60  # Within first minute
    
    def test_reset_context(self, trigger_engine):
        """Reset should clear last stop position."""
        trigger_engine.update_last_stop(50000.0, 1800.0)
        trigger_engine.reset_context()
        
        assert trigger_engine._last_stop_distance == 0.0
        assert trigger_engine._last_stop_time == 0.0
    
    def test_coordinates_returned(self, trigger_engine):
        """Should return valid coordinates."""
        trigger = StopTrigger(
            type=TriggerType.DISTANCE_AFTER_START,
            value=50,
            unit="km"
        )
        
        coords, _, _ = trigger_engine.resolve_trigger(trigger)
        
        assert -90 <= coords.latitude <= 90
        assert -180 <= coords.longitude <= 180
