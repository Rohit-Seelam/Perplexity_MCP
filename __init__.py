"""Perplexity MCP Server - Three complexity levels for AI-powered search and reasoning."""

__version__ = "0.1.0"

# Export main components for package imports
from .client import PerplexityClient
from .config import TOOL_CONFIGS, get_api_key

__all__ = ["PerplexityClient", "TOOL_CONFIGS", "get_api_key"]