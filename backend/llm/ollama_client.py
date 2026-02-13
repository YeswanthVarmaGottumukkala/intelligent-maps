"""
Ollama LLM Client Implementation.
Provides self-hosted Ollama API integration for the LLM abstraction layer.
"""

import json
import logging
from typing import Optional, Dict, Any
import httpx

from llm.client import LLMClient, LLMProvider, LLMResponse
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class OllamaClient(LLMClient):
    """
    Ollama implementation of the LLM client.
    
    Uses HTTP API to communicate with self-hosted Ollama server.
    Optimized for:
    - Map intent extraction
    - JSON structured output
    - Low-latency local inference
    """
    
    # Default map-specific system prompt for Ollama
    MAP_SYSTEM_PROMPT = """You are a map and route planning assistant.
Your task is to extract structured route intent from the user query.

You must identify:
- start location
- destination
- intermediate stops (if any)
- user preferences (scenic, food, avoid highways, etc.)
- constraints (time, distance, stop frequency)

Rules:
- Do not hallucinate locations
- Prefer conservative inference
- Output must be valid JSON
- No natural language explanations"""
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = 60.0
    ):
        """
        Initialize the Ollama client.
        
        Args:
            base_url: Ollama server URL (defaults to settings)
            model: Model to use (defaults to settings, phi3:mini)
            timeout: Request timeout in seconds
        """
        self._base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self._model = model or settings.ollama_model
        self._timeout = timeout
        
    @property
    def provider(self) -> LLMProvider:
        return LLMProvider.OLLAMA
    
    @property
    def model(self) -> str:
        return self._model
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        json_mode: bool = False,
        json_schema: Optional[Dict] = None
    ) -> LLMResponse:
        """
        Generate a completion using Ollama's API.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system instructions (uses MAP_SYSTEM_PROMPT if None)
            temperature: Sampling temperature
            max_tokens: Maximum response tokens (mapped to num_predict)
            json_mode: Request JSON output format
            json_schema: Not directly supported, but JSON instructions added to prompt
            
        Returns:
            LLMResponse with the generated content
        """
        # Build the full prompt with system context
        effective_system = system_prompt or self.MAP_SYSTEM_PROMPT
        
        # For JSON mode, enhance the prompt with format instructions
        if json_mode or json_schema:
            json_instruction = "\n\nIMPORTANT: Respond ONLY with valid JSON. No explanations, no markdown, just the JSON object."
            effective_system = effective_system + json_instruction
            
            # If schema provided, add it as guidance
            if json_schema:
                schema_hint = f"\n\nExpected JSON structure:\n{json.dumps(json_schema.get('schema', json_schema), indent=2)}"
                effective_system = effective_system + schema_hint
        
        # Build the combined prompt for Ollama (system + user)
        full_prompt = f"{effective_system}\n\nUser request:\n{prompt}"
        
        # Build request payload
        payload = {
            "model": self._model,
            "prompt": full_prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            }
        }
        
        # Add JSON format option if supported by model
        if json_mode or json_schema:
            payload["format"] = "json"
        
        url = f"{self._base_url}/api/generate"
        
        logger.debug(f"Ollama request: model={self._model}, url={url}")
        
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
                
                data = response.json()
                content = data.get("response", "")
                
                # Clean up response if needed
                content = self._clean_response(content, json_mode or json_schema is not None)
                
                # Extract metrics
                usage = None
                if "eval_count" in data or "prompt_eval_count" in data:
                    usage = {
                        "prompt_tokens": data.get("prompt_eval_count", 0),
                        "completion_tokens": data.get("eval_count", 0),
                        "total_tokens": data.get("prompt_eval_count", 0) + data.get("eval_count", 0),
                    }
                
                return LLMResponse(
                    content=content,
                    provider=LLMProvider.OLLAMA,
                    model=self._model,
                    raw_response=data,
                    usage=usage,
                    finish_reason="stop" if data.get("done", False) else None
                )
                
        except httpx.TimeoutException:
            logger.error(f"Ollama request timeout after {self._timeout}s")
            raise TimeoutError(f"Ollama request timed out after {self._timeout}s")
        except httpx.HTTPStatusError as e:
            logger.error(f"Ollama HTTP error: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            raise
    
    def _clean_response(self, content: str, expect_json: bool) -> str:
        """
        Clean and validate the response content.
        
        Args:
            content: Raw response content
            expect_json: Whether JSON output was requested
            
        Returns:
            Cleaned content string
        """
        content = content.strip()
        
        if expect_json:
            # Try to extract JSON from the response
            # Sometimes models wrap JSON in markdown code blocks
            if content.startswith("```json"):
                content = content[7:]
            elif content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            # Validate JSON
            try:
                json.loads(content)
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON response from Ollama: {content[:200]}...")
        
        return content
    
    async def health_check(self) -> bool:
        """Check if Ollama server is accessible."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self._base_url}/api/tags")
                return response.status_code == 200
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False
    
    async def list_models(self) -> list:
        """List available models on the Ollama server."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self._base_url}/api/tags")
                response.raise_for_status()
                data = response.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception as e:
            logger.error(f"Failed to list Ollama models: {e}")
            return []
