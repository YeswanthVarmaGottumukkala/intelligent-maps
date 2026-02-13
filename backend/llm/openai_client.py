"""
OpenAI LLM Client Implementation.
Provides OpenAI API integration for the LLM abstraction layer.
"""

import logging
from typing import Optional, Dict, Any
from openai import AsyncOpenAI

from llm.client import LLMClient, LLMProvider, LLMResponse
from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class OpenAIClient(LLMClient):
    """
    OpenAI implementation of the LLM client.
    
    Supports:
    - Chat completions with GPT models
    - JSON mode for structured output
    - Strict JSON schema validation
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        Initialize the OpenAI client.
        
        Args:
            api_key: OpenAI API key (defaults to settings)
            model: Model to use (defaults to settings)
        """
        self._api_key = api_key or settings.openai_api_key
        self._model = model or settings.openai_model
        self._client: Optional[AsyncOpenAI] = None
        
    def _get_client(self) -> AsyncOpenAI:
        """Get or create the async OpenAI client."""
        if self._client is None:
            if not self._api_key:
                raise ValueError("OpenAI API key is required")
            self._client = AsyncOpenAI(api_key=self._api_key)
        return self._client
    
    @property
    def provider(self) -> LLMProvider:
        return LLMProvider.OPENAI
    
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
        Generate a completion using OpenAI's Chat API.
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system instructions
            temperature: Sampling temperature
            max_tokens: Maximum response tokens
            json_mode: Request JSON output format
            json_schema: Strict JSON schema for response validation
            
        Returns:
            LLMResponse with the generated content
        """
        client = self._get_client()
        
        # Build messages
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        # Build request kwargs
        kwargs: Dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        
        # Configure response format
        if json_schema:
            # Use strict JSON schema mode
            kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": json_schema
            }
        elif json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        
        logger.debug(f"OpenAI request: model={self._model}, temp={temperature}")
        
        try:
            response = await client.chat.completions.create(**kwargs)
            
            content = response.choices[0].message.content or ""
            finish_reason = response.choices[0].finish_reason
            
            # Extract usage info
            usage = None
            if response.usage:
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                }
            
            return LLMResponse(
                content=content,
                provider=LLMProvider.OPENAI,
                model=self._model,
                raw_response=response,
                usage=usage,
                finish_reason=finish_reason
            )
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    async def health_check(self) -> bool:
        """Check if OpenAI API is accessible."""
        try:
            client = self._get_client()
            # Simple models list call to verify connectivity
            await client.models.list()
            return True
        except Exception as e:
            logger.warning(f"OpenAI health check failed: {e}")
            return False
