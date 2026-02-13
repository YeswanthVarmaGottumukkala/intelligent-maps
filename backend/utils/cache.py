"""
Caching Utilities.
Provides in-memory caching with TTL support for API responses.
"""

import time
import hashlib
import json
from typing import Any, Optional, Dict
from functools import wraps
from threading import Lock


class TTLCache:
    """
    Thread-safe in-memory cache with time-to-live (TTL) support.
    """
    
    def __init__(self, ttl_seconds: int = 3600, max_size: int = 1000):
        """
        Initialize the cache.
        
        Args:
            ttl_seconds: Default time-to-live for cache entries
            max_size: Maximum number of entries in the cache
        """
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._ttl_seconds = ttl_seconds
        self._max_size = max_size
        self._lock = Lock()
    
    def _generate_key(self, *args, **kwargs) -> str:
        """Generate a cache key from arguments."""
        key_data = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True)
        return hashlib.sha256(key_data.encode()).hexdigest()
    
    def _is_expired(self, entry: Dict[str, Any]) -> bool:
        """Check if a cache entry has expired."""
        return time.time() > entry["expires_at"]
    
    def _cleanup_expired(self):
        """Remove expired entries from the cache."""
        current_time = time.time()
        expired_keys = [
            key for key, entry in self._cache.items()
            if current_time > entry["expires_at"]
        ]
        for key in expired_keys:
            del self._cache[key]
    
    def _evict_oldest(self):
        """Evict the oldest entry if cache is at max size."""
        if len(self._cache) >= self._max_size:
            oldest_key = min(
                self._cache.keys(),
                key=lambda k: self._cache[k]["created_at"]
            )
            del self._cache[oldest_key]
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get a value from the cache.
        
        Args:
            key: The cache key
            
        Returns:
            The cached value or None if not found/expired
        """
        with self._lock:
            entry = self._cache.get(key)
            
            if entry is None:
                return None
            
            if self._is_expired(entry):
                del self._cache[key]
                return None
            
            return entry["value"]
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """
        Set a value in the cache.
        
        Args:
            key: The cache key
            value: The value to cache
            ttl: Optional TTL override in seconds
        """
        with self._lock:
            # Cleanup and evict if needed
            self._cleanup_expired()
            self._evict_oldest()
            
            ttl_seconds = ttl if ttl is not None else self._ttl_seconds
            current_time = time.time()
            
            self._cache[key] = {
                "value": value,
                "created_at": current_time,
                "expires_at": current_time + ttl_seconds
            }
    
    def delete(self, key: str) -> bool:
        """
        Delete a value from the cache.
        
        Args:
            key: The cache key
            
        Returns:
            True if the key was deleted, False if not found
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    def clear(self):
        """Clear all entries from the cache."""
        with self._lock:
            self._cache.clear()
    
    def size(self) -> int:
        """Get the current number of entries in the cache."""
        with self._lock:
            self._cleanup_expired()
            return len(self._cache)


# Global cache instances
route_cache = TTLCache(ttl_seconds=3600)  # 1 hour for routes
places_cache = TTLCache(ttl_seconds=1800)  # 30 minutes for places
geocode_cache = TTLCache(ttl_seconds=86400)  # 24 hours for geocoding


def cached(cache: TTLCache, ttl: Optional[int] = None):
    """
    Decorator for caching function results.
    
    Args:
        cache: The cache instance to use
        ttl: Optional TTL override
        
    Usage:
        @cached(route_cache, ttl=3600)
        async def get_route(origin, destination):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            # Generate cache key
            key = cache._generate_key(func.__name__, *args, **kwargs)
            
            # Check cache
            cached_value = cache.get(key)
            if cached_value is not None:
                return cached_value
            
            # Call function and cache result
            result = await func(*args, **kwargs)
            cache.set(key, result, ttl)
            return result
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            key = cache._generate_key(func.__name__, *args, **kwargs)
            
            cached_value = cache.get(key)
            if cached_value is not None:
                return cached_value
            
            result = func(*args, **kwargs)
            cache.set(key, result, ttl)
            return result
        
        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    
    return decorator
