"""
AI API Module.
Handles LLM integration for intent parsing.
Supports multiple providers through the LLM abstraction layer.
"""

import json
import logging
from typing import Optional

from config import get_settings
from models.ai_schema import (
    ParsedIntent, StopIntent, StopTrigger, 
    INTENT_JSON_SCHEMA, IntentParsingError
)
from llm.router import parse_map_intent, get_llm_client
from llm.client import LLMProvider

logger = logging.getLogger(__name__)
settings = get_settings()


class IntentParsingException(Exception):
    """Raised when intent parsing fails."""
    pass


# System prompt for intent parsing
SYSTEM_PROMPT = """You are an intelligent trip planning assistant that extracts structured stop information from natural language instructions.

Your task is to parse user instructions about where they want to stop during a road trip and output a structured JSON format.

Guidelines:
1. Extract ALL stops mentioned in the user's instructions
2. Identify the category of each stop (e.g., coffee_shop, restaurant, gas_station, rest_area, pharmacy, grocery, hotel, attraction)
3. Extract any specific keywords or preferences (e.g., "Starbucks", "drive-through", "healthy", "cheap")
4. Determine the trigger for each stop - when should it happen:
   - time_after_start: A specific time after starting the trip (e.g., "after 2 hours")
   - time_after_last_stop: Time after the previous stop (e.g., "then 30 minutes later")
   - distance_after_start: A specific distance from start (e.g., "at 100 km")
   - distance_after_last_stop: Distance after the previous stop
   - periodic_time: Recurring stops based on time (e.g., "every 2 hours")
   - periodic_distance: Recurring stops based on distance (e.g., "every 100 km")

5. Infer reasonable values when not explicitly stated:
   - "stop for coffee in the morning" → time_after_start, ~1-2 hours
   - "get lunch" → time_after_start, ~3-4 hours (around noon if typical morning departure)
   - "take a break halfway" → distance_after_start, 50% of estimated trip
   - "coffee stop" without timing → time_after_start, ~1-2 hours

6. Use appropriate units:
   - Time triggers: minutes or hours
   - Distance triggers: km or miles (default to km unless user specifies miles)

7. Handle complex instructions with multiple stops in sequence

Examples:
- "Stop for coffee after 1 hour, then lunch 2 hours later" → Two stops with different trigger types
- "Take a break every 2 hours" → One periodic stop
- "I want to get gas at 50 miles and grab Starbucks" → Two stops, one distance-based, one to infer

Always output valid JSON matching the schema. If no stops can be extracted, return an empty stops array."""


async def parse_intent(text: str) -> ParsedIntent:
    """
    Parse natural language text into structured intent.
    
    Uses the configured LLM provider (Ollama by default, OpenAI as fallback).
    
    Args:
        text: User's natural language instructions
        
    Returns:
        ParsedIntent with structured stop information
        
    Raises:
        IntentParsingException: If parsing fails
    """
    if not text or not text.strip():
        return ParsedIntent(stops=[], raw_text=text)
    
    try:
        # Use the LLM router to get response from configured provider
        response = await parse_map_intent(
            text=f"Parse the following trip instructions:\n\n{text}",
            json_schema=INTENT_JSON_SCHEMA,
            system_prompt=SYSTEM_PROMPT,
            use_fallback=True  # Fallback to OpenAI if Ollama fails
        )
        
        content = response.content
        
        if not content:
            raise IntentParsingException(f"Empty response from {response.provider.value}")
        
        # Parse JSON response
        try:
            parsed_data = json.loads(content)
        except json.JSONDecodeError as e:
            logger.warning(f"Invalid JSON from {response.provider.value}: {content[:200]}")
            raise IntentParsingException(f"Invalid JSON response: {e}")
        
        # Validate and construct models
        stops = []
        for stop_data in parsed_data.get("stops", []):
            try:
                trigger = StopTrigger(
                    type=stop_data["trigger"]["type"],
                    value=stop_data["trigger"]["value"],
                    unit=stop_data["trigger"]["unit"]
                )
                
                stop = StopIntent(
                    category=stop_data["category"],
                    keywords=stop_data.get("keywords", []),
                    trigger=trigger
                )
                stops.append(stop)
                
            except (KeyError, ValueError) as e:
                # Skip invalid stops but continue processing
                logger.warning(f"Skipping invalid stop: {e}")
                continue
        
        return ParsedIntent(
            stops=stops,
            raw_text=text,
            confidence_score=_estimate_confidence(response, stops)
        )
        
    except IntentParsingException:
        raise
    except Exception as e:
        raise IntentParsingException(f"LLM API error: {str(e)}")


def _estimate_confidence(response, stops: list) -> float:
    """
    Estimate confidence score based on response quality.
    
    This is a heuristic based on:
    - Whether stops were extracted
    - Finish reason
    - Provider used (OpenAI slightly higher baseline)
    """
    if not stops:
        return 0.3  # Low confidence if no stops extracted
    
    # Base confidence from finish status
    if response.is_complete:
        base_confidence = 0.9
    else:
        base_confidence = 0.7
    
    # Slight adjustment based on provider
    if response.provider == LLMProvider.OPENAI:
        return min(1.0, base_confidence + 0.05)
    else:
        return base_confidence


async def validate_intent(intent: ParsedIntent) -> list:
    """
    Validate a parsed intent for logical consistency.
    
    Args:
        intent: The parsed intent to validate
        
    Returns:
        List of validation warnings (empty if valid)
    """
    warnings = []
    
    for i, stop in enumerate(intent.stops):
        # Check for unreasonable values
        if stop.trigger.unit in ["minutes", "hours"]:
            hours = stop.trigger.value
            if stop.trigger.unit == "minutes":
                hours = stop.trigger.value / 60
            
            if hours > 24:
                warnings.append(
                    f"Stop {i+1} ({stop.category}): Trigger time of {hours:.1f} hours "
                    "seems unusually long for a single trip"
                )
        
        elif stop.trigger.unit in ["km", "miles"]:
            km = stop.trigger.value
            if stop.trigger.unit == "miles":
                km = stop.trigger.value * 1.60934
            
            if km > 2000:
                warnings.append(
                    f"Stop {i+1} ({stop.category}): Trigger distance of {km:.0f} km "
                    "seems unusually long"
                )
    
    return warnings


# ============================================
# Legacy compatibility - these are preserved
# for any code that directly imports them
# ============================================

from openai import AsyncOpenAI

_legacy_client: Optional[AsyncOpenAI] = None


def get_openai_client() -> AsyncOpenAI:
    """
    Get or create OpenAI client.
    
    DEPRECATED: Use llm.router.get_llm_client() instead.
    This is kept for backward compatibility.
    """
    global _legacy_client
    if _legacy_client is None:
        _legacy_client = AsyncOpenAI(api_key=settings.openai_api_key)
    return _legacy_client
