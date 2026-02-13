"""
LLM Provider Abstraction Layer.
Supports multiple LLM backends (OpenAI, Ollama) with a unified interface.
"""

from llm.client import LLMClient, LLMProvider, LLMResponse
from llm.router import get_llm_client, parse_map_intent
from llm.openai_client import OpenAIClient
from llm.ollama_client import OllamaClient

__all__ = [
    "LLMClient",
    "LLMProvider",
    "LLMResponse",
    "OpenAIClient",
    "OllamaClient",
    "get_llm_client",
    "parse_map_intent",
]
