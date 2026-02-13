"""
Configuration module for the Voice-Driven Trip Planner.
Loads environment variables and provides centralized config access.
"""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # API Keys (optional for testing, required for production)
    google_maps_api_key: str = ""
    openai_api_key: str = ""
    
    # LLM Provider Configuration
    default_llm: str = "OLLAMA"  # OLLAMA or OPENAI
    
    # Ollama Configuration
    ollama_base_url: str = "http://35.244.2.181:11434"
    ollama_model: str = "phi3:mini"
    
    # OpenAI Configuration
    openai_model: str = "gpt-4o"
    openai_temperature: float = 0.0
    openai_max_tokens: int = 1024
    
    # Google Maps Configuration
    google_routes_api_url: str = "https://routes.googleapis.com/directions/v2:computeRoutes"
    google_places_api_url: str = "https://places.googleapis.com/v1/places:searchNearby"
    google_geocoding_api_url: str = "https://maps.googleapis.com/maps/api/geocode/json"
    
    # Default Search Configuration
    default_search_radius_meters: int = 5000
    max_search_radius_meters: int = 50000
    min_search_radius_meters: int = 1000
    
    # Route Configuration
    default_travel_mode: str = "DRIVE"
    route_preference: str = "TRAFFIC_AWARE"
    
    # Cache Configuration
    cache_ttl_seconds: int = 3600
    enable_cache: bool = True
    
    # Application Configuration
    app_name: str = "Voice-Driven Trip Planner"
    app_version: str = "1.0.0"
    debug: bool = False
    
    def validate_for_production(self) -> bool:
        """Validate that required API keys are set for production use."""
        if not self.google_maps_api_key:
            raise ValueError("GOOGLE_MAPS_API_KEY is required")
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required")
        return True


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached application settings.
    Uses lru_cache to ensure settings are only loaded once.
    """
    return Settings()
