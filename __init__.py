"""Perplexity MCP Server - Three complexity levels for AI-powered search and reasoning."""

__version__ = "0.1.0"

# Export main components for package imports
from .client import PerplexityClient
from .config import (
    TOOL_CONFIGS, 
    get_api_key, 
    get_fallback_api_key,
    get_second_backup_api_key,
    get_all_api_keys,
    KEY_RETRY_COOLDOWN,
    MAX_RETRIES_PER_KEY,
    CLIENT_CACHE_TTL
)
from .server import PerplexityClientManager, client_manager, get_perplexity_client

__all__ = [
    # Core client
    "PerplexityClient",
    
    # Configuration
    "TOOL_CONFIGS",
    "get_api_key",
    "get_fallback_api_key", 
    "get_second_backup_api_key",
    "get_all_api_keys",
    "KEY_RETRY_COOLDOWN",
    "MAX_RETRIES_PER_KEY", 
    "CLIENT_CACHE_TTL",
    
    # Server components
    "PerplexityClientManager",
    "client_manager",
    "get_perplexity_client"
]