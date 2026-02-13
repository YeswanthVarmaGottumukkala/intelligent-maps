"""
AI Intent Schema Models.
Defines the structured output format for LLM intent parsing.
"""

from pydantic import BaseModel, Field, field_validator
from typing import List, Literal, Optional
from enum import Enum


class TriggerType(str, Enum):
    """Enumeration of supported trigger types."""
    TIME_AFTER_START = "time_after_start"
    TIME_AFTER_LAST_STOP = "time_after_last_stop"
    DISTANCE_AFTER_START = "distance_after_start"
    DISTANCE_AFTER_LAST_STOP = "distance_after_last_stop"
    PERIODIC_TIME = "periodic_time"
    PERIODIC_DISTANCE = "periodic_distance"


class TimeUnit(str, Enum):
    """Time units for triggers."""
    MINUTES = "minutes"
    HOURS = "hours"


class DistanceUnit(str, Enum):
    """Distance units for triggers."""
    KM = "km"
    MILES = "miles"


class StopTrigger(BaseModel):
    """
    Defines when a stop should be triggered on the route.
    """
    type: TriggerType = Field(
        ...,
        description="The type of trigger that determines when the stop occurs"
    )
    value: float = Field(
        ...,
        gt=0,
        description="The numeric value for the trigger (e.g., 30 for 30 minutes)"
    )
    unit: Literal["minutes", "hours", "km", "miles"] = Field(
        ...,
        description="The unit for the trigger value"
    )
    
    @field_validator("unit")
    @classmethod
    def validate_unit_matches_trigger_type(cls, v, info):
        """Ensure unit type matches trigger type (time vs distance)."""
        trigger_type = info.data.get("type")
        if trigger_type:
            is_time_trigger = "time" in trigger_type.value.lower()
            is_time_unit = v in ["minutes", "hours"]
            
            if is_time_trigger and not is_time_unit:
                raise ValueError(
                    f"Time-based trigger '{trigger_type}' requires time unit (minutes/hours), got '{v}'"
                )
            if not is_time_trigger and is_time_unit:
                raise ValueError(
                    f"Distance-based trigger '{trigger_type}' requires distance unit (km/miles), got '{v}'"
                )
        return v


class StopIntent(BaseModel):
    """
    Represents a single stop intent extracted from user input.
    """
    category: str = Field(
        ...,
        min_length=1,
        description="The category of place to stop at (e.g., coffee, restaurant, gas_station)"
    )
    keywords: List[str] = Field(
        default_factory=list,
        description="Additional search keywords to refine the place search"
    )
    trigger: StopTrigger = Field(
        ...,
        description="When this stop should be triggered on the route"
    )
    
    @field_validator("category")
    @classmethod
    def normalize_category(cls, v):
        """Normalize category to lowercase and strip whitespace."""
        return v.lower().strip()
    
    @field_validator("keywords")
    @classmethod
    def normalize_keywords(cls, v):
        """Normalize keywords to lowercase and remove empty strings."""
        return [kw.lower().strip() for kw in v if kw.strip()]


class ParsedIntent(BaseModel):
    """
    The complete parsed intent from user natural language input.
    """
    stops: List[StopIntent] = Field(
        default_factory=list,
        description="List of stops to be made during the trip"
    )
    raw_text: Optional[str] = Field(
        default=None,
        description="The original user input text"
    )
    confidence_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Confidence score of the intent parsing (0-1)"
    )
    
    @field_validator("stops")
    @classmethod
    def validate_stops_not_empty(cls, v):
        """Ensure at least one stop is parsed if stops list is provided."""
        # Allow empty stops list - user might just want directions
        return v


class IntentParsingError(BaseModel):
    """
    Error response when intent parsing fails.
    """
    error_type: str = Field(
        ...,
        description="Type of error that occurred"
    )
    message: str = Field(
        ...,
        description="Human-readable error message"
    )
    raw_text: Optional[str] = Field(
        default=None,
        description="The original input that caused the error"
    )
    details: Optional[dict] = Field(
        default=None,
        description="Additional error details"
    )


# JSON Schema for OpenAI function calling
INTENT_JSON_SCHEMA = {
    "name": "parse_trip_intent",
    "description": "Parse natural language trip instructions into structured stop intents",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "stops": {
                "type": "array",
                "description": "List of stops to make during the trip",
                "items": {
                    "type": "object",
                    "properties": {
                        "category": {
                            "type": "string",
                            "description": "Category of place (e.g., coffee_shop, restaurant, gas_station, rest_area, pharmacy, grocery)"
                        },
                        "keywords": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Additional keywords to refine search (e.g., ['starbucks', 'drive-through'])"
                        },
                        "trigger": {
                            "type": "object",
                            "properties": {
                                "type": {
                                    "type": "string",
                                    "enum": [
                                        "time_after_start",
                                        "time_after_last_stop", 
                                        "distance_after_start",
                                        "distance_after_last_stop",
                                        "periodic_time",
                                        "periodic_distance"
                                    ],
                                    "description": "When to trigger this stop"
                                },
                                "value": {
                                    "type": "number",
                                    "description": "Numeric value for the trigger"
                                },
                                "unit": {
                                    "type": "string",
                                    "enum": ["minutes", "hours", "km", "miles"],
                                    "description": "Unit for the trigger value"
                                }
                            },
                            "required": ["type", "value", "unit"],
                            "additionalProperties": False
                        }
                    },
                    "required": ["category", "keywords", "trigger"],
                    "additionalProperties": False
                }
            }
        },
        "required": ["stops"],
        "additionalProperties": False
    }
}
