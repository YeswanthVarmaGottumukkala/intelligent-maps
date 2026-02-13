"""
LLM Router.
Handles provider selection and fallback logic.
"""

import json
import logging
from typing import Optional, Dict, Any

from llm.client import LLMClient, LLMProvider, LLMResponse
from llm.openai_client import OpenAIClient
from llm.ollama_client import OllamaClient
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


# Singleton clients
_openai_client: Optional[OpenAIClient] = None
_ollama_client: Optional[OllamaClient] = None


def get_openai_client() -> OpenAIClient:
    """Get or create the OpenAI client singleton."""
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAIClient()
    return _openai_client


def get_ollama_client() -> OllamaClient:
    """Get or create the Ollama client singleton."""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client


def get_llm_client(provider: Optional[LLMProvider] = None) -> LLMClient:
    """
    Get an LLM client based on the specified or default provider.
    
    Args:
        provider: Specific provider to use (optional)
        
    Returns:
        LLMClient instance for the requested provider
        
    Router Logic:
        - If provider is explicitly specified, use that provider
        - Otherwise, use DEFAULT_LLM from settings
        - Default is OLLAMA for development/demos
    """
    if provider is None:
        provider = LLMProvider(settings.default_llm)
    
    if provider == LLMProvider.OLLAMA:
        return get_ollama_client()
    else:
        return get_openai_client()


async def parse_map_intent(
    text: str,
    json_schema: Optional[Dict] = None,
    system_prompt: Optional[str] = None,
    use_fallback: bool = True
) -> LLMResponse:
    """
    Parse map/route intent using the configured LLM provider.
    
    This is the primary entry point for intent extraction.
    Uses Ollama by default for:
    - Cost efficiency
    - Development speed
    - JSON extraction tasks
    
    Optionally falls back to OpenAI if Ollama fails.
    
    Args:
        text: User's natural language query
        json_schema: Expected JSON output schema
        system_prompt: Custom system prompt (optional)
        use_fallback: Whether to fallback to OpenAI on failure
        
    Returns:
        LLMResponse with parsed intent
        
    Raises:
        Exception: If all providers fail
    """
    default_provider = LLMProvider(settings.default_llm)
    
    # Get the primary client
    primary_client = get_llm_client(default_provider)
    
    logger.info(f"Parsing map intent with {default_provider.value}")
    
    try:
        response = await primary_client.generate(
            prompt=text,
            system_prompt=system_prompt,
            temperature=0.0,
            max_tokens=settings.openai_max_tokens,
            json_mode=True,
            json_schema=json_schema
        )
        
        logger.debug(f"Got response from {default_provider.value}: {len(response.content)} chars")
        return response
        
    except Exception as e:
        logger.warning(f"{default_provider.value} failed: {e}")
        
        # Attempt fallback if enabled and we're not already using OpenAI
        if use_fallback and default_provider == LLMProvider.OLLAMA:
            logger.info("Falling back to OpenAI...")
            
            try:
                fallback_client = get_openai_client()
                response = await fallback_client.generate(
                    prompt=text,
                    system_prompt=system_prompt,
                    temperature=0.0,
                    max_tokens=settings.openai_max_tokens,
                    json_mode=True,
                    json_schema=json_schema
                )
                
                logger.info("Fallback to OpenAI succeeded")
                return response
                
            except Exception as fallback_error:
                logger.error(f"OpenAI fallback also failed: {fallback_error}")
                raise Exception(
                    f"All LLM providers failed. Primary ({default_provider.value}): {e}, "
                    f"Fallback (OpenAI): {fallback_error}"
                )
        
        raise


async def check_providers_health() -> Dict[str, bool]:
    """
    Check the health of all configured LLM providers.
    
    Returns:
        Dict mapping provider name to health status
    """
    results = {}
    
    # Check OpenAI
    try:
        openai = get_openai_client()
        results["openai"] = await openai.health_check()
    except Exception:
        results["openai"] = False
    
    # Check Ollama
    try:
        ollama = get_ollama_client()
        results["ollama"] = await ollama.health_check()
    except Exception:
        results["ollama"] = False
    
    return results


# Use cases enumeration for clarity
class LLMUseCase:
    """Define which provider should be used for each use case."""
    
    # Use Ollama for these (cost-effective, fast)
    INTENT_EXTRACTION = LLMProvider.OLLAMA
    JSON_GENERATION = LLMProvider.OLLAMA
    ROUTE_PARSING = LLMProvider.OLLAMA
    DEVELOPMENT_TESTING = LLMProvider.OLLAMA
    
    # Use OpenAI for these (higher quality needed)
    COMPLEX_REASONING = LLMProvider.OPENAI
    NATURAL_LANGUAGE_EXPLANATION = LLMProvider.OPENAI
    USER_FACING_SUMMARY = LLMProvider.OPENAI


def get_client_for_use_case(use_case: str) -> LLMClient:
    """
    Get the appropriate client for a specific use case.
    
    Args:
        use_case: The use case category
        
    Returns:
        Appropriate LLMClient for the use case
    """
    openai_use_cases = {
        "complex_reasoning",
        "natural_language_explanation", 
        "user_facing_summary",
        "high_quality_summary",
    }
    
    if use_case.lower() in openai_use_cases:
        return get_openai_client()
    else:
        # Default to configured default (Ollama for dev/demos)
        return get_llm_client()
