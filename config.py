"""Configuration management for Perplexity MCP."""

import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def get_api_key() -> str:
    """Get and validate the Perplexity API key."""
    api_key = os.getenv("PERPLEXITY_API_KEY")
    if not api_key:
        print("Error: PERPLEXITY_API_KEY environment variable is required", file=sys.stderr)
        print("Please set your API key in a .env file or environment variable", file=sys.stderr)
        raise ValueError("PERPLEXITY_API_KEY is required")
    return api_key


def get_fallback_api_key() -> str | None:
    """Get the fallback Perplexity API key if available."""
    return os.getenv("PERPLEXITY_FALLBACK_KEY")


def get_second_backup_api_key() -> str | None:
    """Get the second backup Perplexity API key if available."""
    return os.getenv("PERPLEXITY_SECOND_BACKUP_KEY")


def get_all_api_keys() -> list[str]:
    """
    Get all available API keys in order of preference.
    
    Returns:
        List of API keys (primary, fallback, second backup) that are available
    """
    keys = []
    
    # Primary key (required)
    primary_key = get_api_key()
    keys.append(primary_key)
    
    # Fallback key (optional)
    fallback_key = get_fallback_api_key()
    if fallback_key:
        keys.append(fallback_key)
    
    # Second backup key (optional) 
    second_backup_key = get_second_backup_api_key()
    if second_backup_key:
        keys.append(second_backup_key)
    
    return keys


# Perplexity API configuration
PERPLEXITY_BASE_URL = "https://api.perplexity.ai"
PERPLEXITY_TIMEOUT = 300  # 5 minutes default timeout

# Client management configuration
KEY_RETRY_COOLDOWN = 300  # 5 minutes before retrying a failed key
MAX_RETRIES_PER_KEY = 3   # Maximum retries per key before marking as failed
CLIENT_CACHE_TTL = 3600   # 1 hour client cache time-to-live

# Tool configurations
TOOL_CONFIGS = {
    "small": {
        "model": "sonar-pro"
    },
    "medium": {
        "model": "sonar-reasoning-pro",
        "reasoning_effort": "medium",
        "web_search_options": {
            "search_context_size": "medium"
        }
    },
    "large": {
        "model": "sonar-deep-research",
        "reasoning_effort": "high", 
        "web_search_options": {
            "search_context_size": "high"
        }
    }
}