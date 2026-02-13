"""
LLM Client Abstract Interface.
Defines the contract for all LLM provider implementations.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional, Any, Dict


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    OPENAI = "OPENAI"
    OLLAMA = "OLLAMA"


@dataclass
class LLMResponse:
    """
    Standardized response from any LLM provider.
    """
    content: str
    provider: LLMProvider
    model: str
    raw_response: Optional[Any] = None
    usage: Optional[Dict[str, int]] = None
    finish_reason: Optional[str] = None
    
    @property
    def is_complete(self) -> bool:
        """Check if the response completed normally."""
        return self.finish_reason in ["stop", None]


class LLMClient(ABC):
    """
    Abstract base class for LLM clients.
    All provider implementations must inherit from this class.
    """
    
    @property
    @abstractmethod
    def provider(self) -> LLMProvider:
        """Return the provider type."""
        pass
    
    @property
    @abstractmethod
    def model(self) -> str:
        """Return the model name being used."""
        pass
    
    @abstractmethod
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
        Generate a completion from the LLM.
        
        Args:
            prompt: The user prompt/query
            system_prompt: Optional system instructions
            temperature: Sampling temperature (0.0 = deterministic)
            max_tokens: Maximum tokens in response
            json_mode: Whether to request JSON output
            json_schema: Optional JSON schema for structured output (OpenAI only)
            
        Returns:
            LLMResponse with the generated content
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check if the LLM provider is accessible.
        
        Returns:
            True if provider is healthy, False otherwise
        """
        pass
