"""
Place Ranker.
Ranks place candidates based on multiple criteria.
"""

from typing import List, Optional
from models.trip_models import PlaceDetails, RouteContext, Coordinates
from core.polyline_utils import find_nearest_point_on_route, calculate_detour_distance


class PlaceRanker:
    """
    Ranks places based on multiple weighted criteria:
    - Detour distance (minimize)
    - Rating (maximize)
    - Number of ratings (maximize)
    - Open now (boolean preference)
    
    Weights can be customized for different use cases.
    """
    
    # Default weights (sum to 1.0)
    DEFAULT_WEIGHTS = {
        "detour": 0.4,       # Minimize detour
        "rating": 0.3,       # High ratings preferred
        "popularity": 0.15,  # More ratings = more reliable
        "open_now": 0.15     # Open places preferred
    }
    
    def __init__(
        self,
        route_context: RouteContext,
        weights: Optional[dict] = None
    ):
        """
        Initialize the ranker.
        
        Args:
            route_context: The route context for detour calculations
            weights: Optional custom weights dict
        """
        self.route_context = route_context
        self.weights = weights or self.DEFAULT_WEIGHTS
    
    def _normalize_score(self, value: float, min_val: float, max_val: float) -> float:
        """
        Normalize a value to 0-1 range.
        
        Args:
            value: The value to normalize
            min_val: Minimum possible value
            max_val: Maximum possible value
            
        Returns:
            Normalized score between 0 and 1
        """
        if max_val == min_val:
            return 1.0
        return (value - min_val) / (max_val - min_val)
    
    def _calculate_detour_score(
        self, 
        place: PlaceDetails, 
        trigger_point: Coordinates
    ) -> float:
        """
        Calculate detour score (0 = far, 1 = on route).
        
        OPTIMIZED: Uses simple distance from trigger point as proxy.
        The trigger point is already ON the route, so distance from
        place to trigger point ≈ detour distance. This avoids expensive
        route searching for each place.
        
        Args:
            place: The place to score
            trigger_point: The planned trigger location
            
        Returns:
            Score between 0 and 1 (higher = less detour)
        """
        # Simple Haversine distance from place to trigger point
        # This is a good proxy since trigger is already on the route
        from math import radians, sin, cos, sqrt, atan2
        
        lat1 = radians(trigger_point.latitude)
        lat2 = radians(place.coordinates.latitude)
        dlat = radians(place.coordinates.latitude - trigger_point.latitude)
        dlon = radians(place.coordinates.longitude - trigger_point.longitude)
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        one_way = 6371000 * c  # Earth radius in meters
        
        detour = one_way * 2  # Round trip
        
        # Store for later use
        place.detour_distance_meters = detour
        
        # Score: Less detour = higher score
        # 5km detour = ~0.5 score, 10km = ~0 score
        max_detour = 10000  # 10km reference
        score = max(0.0, 1.0 - (detour / max_detour))
        
        return score
    
    def _calculate_rating_score(self, place: PlaceDetails) -> float:
        """
        Calculate rating score.
        
        Args:
            place: The place to score
            
        Returns:
            Score between 0 and 1
        """
        if place.rating is None:
            return 0.5  # Neutral for unknown ratings
        
        # Ratings are typically 1-5
        # Normalize to 0-1
        return (place.rating - 1) / 4
    
    def _calculate_popularity_score(self, place: PlaceDetails) -> float:
        """
        Calculate popularity score based on number of ratings.
        
        Args:
            place: The place to score
            
        Returns:
            Score between 0 and 1
        """
        if place.user_ratings_total is None:
            return 0.0
        
        # Logarithmic scaling for popularity
        # 10 ratings = 0.33, 100 = 0.66, 1000 = 1.0
        import math
        if place.user_ratings_total <= 0:
            return 0.0
        
        score = min(1.0, math.log10(place.user_ratings_total) / 3)
        return score
    
    def _calculate_open_score(self, place: PlaceDetails) -> float:
        """
        Calculate open status score.
        
        Args:
            place: The place to score
            
        Returns:
            1.0 if open, 0.0 if closed, 0.5 if unknown
        """
        if place.is_open_now is None:
            return 0.5  # Unknown
        return 1.0 if place.is_open_now else 0.0
    
    def calculate_composite_score(
        self, 
        place: PlaceDetails,
        trigger_point: Coordinates
    ) -> float:
        """
        Calculate the composite ranking score for a place.
        
        Args:
            place: The place to score
            trigger_point: The planned trigger location
            
        Returns:
            Composite score between 0 and 1
        """
        scores = {
            "detour": self._calculate_detour_score(place, trigger_point),
            "rating": self._calculate_rating_score(place),
            "popularity": self._calculate_popularity_score(place),
            "open_now": self._calculate_open_score(place)
        }
        
        # Weighted sum
        composite = sum(
            scores[key] * self.weights.get(key, 0)
            for key in scores
        )
        
        return composite
    
    def rank_places(
        self,
        candidates: List[PlaceDetails],
        trigger_point: Coordinates,
        top_n: Optional[int] = None
    ) -> List[PlaceDetails]:
        """
        Rank a list of place candidates.
        
        Args:
            candidates: List of places to rank
            trigger_point: The planned trigger location
            top_n: Optional limit on number of results
            
        Returns:
            Sorted list of places (best first)
        """
        if not candidates:
            return []
        
        # Calculate scores
        scored = []
        for place in candidates:
            score = self.calculate_composite_score(place, trigger_point)
            scored.append((score, place))
        
        # Sort by score descending
        scored.sort(key=lambda x: x[0], reverse=True)
        
        # Extract places
        ranked = [place for _, place in scored]
        
        if top_n:
            return ranked[:top_n]
        
        return ranked
    
    def get_best_place(
        self,
        candidates: List[PlaceDetails],
        trigger_point: Coordinates
    ) -> Optional[PlaceDetails]:
        """
        Get the best place from candidates.
        
        Args:
            candidates: List of places to evaluate
            trigger_point: The planned trigger location
            
        Returns:
            The best place, or None if no candidates
        """
        ranked = self.rank_places(candidates, trigger_point, top_n=1)
        return ranked[0] if ranked else None


def rank_places(
    candidates: List[PlaceDetails],
    route_context: RouteContext,
    trigger_point: Coordinates,
    weights: Optional[dict] = None
) -> List[PlaceDetails]:
    """
    Convenience function to rank places.
    
    Args:
        candidates: List of places to rank
        route_context: The route context
        trigger_point: The planned trigger location
        weights: Optional custom weights
        
    Returns:
        Ranked list of places
    """
    ranker = PlaceRanker(route_context, weights)
    return ranker.rank_places(candidates, trigger_point)


def get_best_place(
    candidates: List[PlaceDetails],
    route_context: RouteContext,
    trigger_point: Coordinates,
    weights: Optional[dict] = None
) -> Optional[PlaceDetails]:
    """
    Convenience function to get the best place.
    
    Args:
        candidates: List of places to evaluate
        route_context: The route context
        trigger_point: The planned trigger location
        weights: Optional custom weights
        
    Returns:
        The best place, or None if no candidates
    """
    ranker = PlaceRanker(route_context, weights)
    return ranker.get_best_place(candidates, trigger_point)
