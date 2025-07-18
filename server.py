"""Perplexity MCP Server with three complexity levels."""

import logging
import sys
import time
from typing import Dict, List, Any, Optional
from typing_extensions import TypedDict

from mcp.server.fastmcp import FastMCP

from client import PerplexityClient
from config import TOOL_CONFIGS, CLIENT_CACHE_TTL

# Type definition for message format
class Message(TypedDict):
    role: str  # Must be "user" or "assistant"
    content: str

# Configure logging to stderr (critical for MCP protocol)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)]
)

logger = logging.getLogger(__name__)

# Initialize FastMCP server
mcp = FastMCP("Perplexity MCP")


class PerplexityClientManager:
    """Manages Perplexity client instances with caching and multi-key support."""
    
    _instance: Optional['PerplexityClientManager'] = None
    _client: Optional[PerplexityClient] = None
    _client_creation_time: Optional[float] = None
    
    def __new__(cls) -> 'PerplexityClientManager':
        """Singleton pattern implementation."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_client(self) -> PerplexityClient:
        """
        Get a cached Perplexity client or create a new one if needed.
        
        Returns:
            PerplexityClient: Active client instance
        """
        current_time = time.time()
        
        # Check if we need to create a new client
        if (self._client is None or 
            self._client_creation_time is None or 
            current_time - self._client_creation_time > CLIENT_CACHE_TTL):
            
            # Create new client
            self._client = PerplexityClient()
            self._client_creation_time = current_time
            
            logger.info("Created new Perplexity client instance")
            
            # Log key status
            status = self._client.get_key_status()
            logger.info(f"Client initialized with {status['total_keys']} keys, {status['available_keys']} available")
        
        return self._client
    
    def reset_client(self) -> None:
        """Force creation of a new client on next request."""
        if self._client:
            logger.info("Resetting Perplexity client")
            self._client = None
            self._client_creation_time = None
    
    def reset_key_states(self) -> None:
        """Reset all key states to active (useful for recovery)."""
        if self._client:
            self._client.reset_key_states()
            logger.info("Reset all key states via client manager")
        else:
            logger.warning("No client instance to reset key states")
    
    def get_client_status(self) -> Dict[str, Any]:
        """Get comprehensive status of the client manager and keys."""
        if self._client is None:
            return {
                "client_cached": False,
                "cache_age": None,
                "key_status": None
            }
        
        current_time = time.time()
        cache_age = current_time - self._client_creation_time if self._client_creation_time else None
        
        return {
            "client_cached": True,
            "cache_age": cache_age,
            "cache_ttl": CLIENT_CACHE_TTL,
            "key_status": self._client.get_key_status()
        }


# Global client manager instance
client_manager = PerplexityClientManager()


def get_perplexity_client() -> PerplexityClient:
    """Get a cached Perplexity client instance with multi-key support."""
    return client_manager.get_client()


@mcp.tool()
def perplexity_small(query: str, messages: List[Message] = None) -> Dict[str, Any]:
    """
    Quick and reliable queries using Perplexity's sonar-pro model.
    
    Best for: Fast factual questions, basic research, immediate answers.
    Uses default parameters for optimal speed and cost-effectiveness.
    
    Args:
        query: The question or prompt to send to Perplexity
        messages: Optional conversation context. MUST follow alternating user/assistant pattern.
                 
                 IMPORTANT: Messages must alternate between user and assistant roles.
                 First message MUST be from user. Last message before query MUST be from assistant.
                 
                 Example format:
                 [
                     {"role": "user", "content": "What is machine learning?"},
                     {"role": "assistant", "content": "Machine learning is..."},
                     {"role": "user", "content": "Tell me more about neural networks"},
                     {"role": "assistant", "content": "Neural networks are..."}
                 ]
                 
                 DO NOT send only assistant messages or consecutive same-role messages.
    
    Returns:
        Dictionary with content and citations
    """
    try:
        client = get_perplexity_client()
        
        # Prepare messages
        if messages is None:
            messages = []
        
        # Add the current query
        messages.append({"role": "user", "content": query})
        
        # Get tool configuration
        config = TOOL_CONFIGS["small"]
        
        # Make API request
        response = client.chat_completion(messages=messages, **config)
        
        # Format and return response
        formatted_response = client.format_response(response)
        
        # Log if fallback was used
        if "fallback" in str(response.get("error", "")).lower():
            logger.info("perplexity_small: Fallback API key was used")
        
        return formatted_response
        
    except Exception as e:
        logger.exception("Error in perplexity_small")
        return {
            "error": "tool_error",
            "message": f"Failed to process query: {str(e)}"
        }


@mcp.tool()
def perplexity_medium(query: str, messages: List[Message] = None) -> Dict[str, Any]:
    """
    Enhanced reasoning with moderate search depth using sonar-reasoning-pro.
    
    Best for: Complex questions requiring analysis, moderate research depth, 
    technical explanations with citations.
    Uses medium reasoning effort and search context size.
    
    Args:
        query: The question or prompt to send to Perplexity
        messages: Optional conversation context. MUST follow alternating user/assistant pattern.
                 
                 IMPORTANT: Messages must alternate between user and assistant roles.
                 First message MUST be from user. Last message before query MUST be from assistant.
                 
                 Example format:
                 [
                     {"role": "user", "content": "What is machine learning?"},
                     {"role": "assistant", "content": "Machine learning is..."},
                     {"role": "user", "content": "Tell me more about neural networks"},
                     {"role": "assistant", "content": "Neural networks are..."}
                 ]
                 
                 DO NOT send only assistant messages or consecutive same-role messages.
    
    Returns:
        Dictionary with content and citations
    """
    try:
        client = get_perplexity_client()
        
        # Prepare messages
        if messages is None:
            messages = []
        
        # Add the current query
        messages.append({"role": "user", "content": query})
        
        # Get tool configuration
        config = TOOL_CONFIGS["medium"]
        
        # Make API request
        response = client.chat_completion(messages=messages, **config)
        
        # Format and return response
        formatted_response = client.format_response(response)
        
        # Log if fallback was used
        if "fallback" in str(response.get("error", "")).lower():
            logger.info("perplexity_medium: Fallback API key was used")
        
        return formatted_response
        
    except Exception as e:
        logger.exception("Error in perplexity_medium")
        return {
            "error": "tool_error",
            "message": f"Failed to process query: {str(e)}"
        }


@mcp.tool()
def perplexity_large(query: str, messages: List[Message] = None) -> Dict[str, Any]:
    """
    Comprehensive research with maximum depth using sonar-deep-research.
    
    Best for: Deep research tasks, comprehensive analysis, complex multi-step reasoning,
    academic research, detailed technical investigations.
    Uses high reasoning effort and search context size.
    
    WARNING: This tool may take significantly longer (potentially 10-30 minutes) 
    and may timeout on very complex queries.
    
    Args:
        query: The question or prompt to send to Perplexity
        messages: Optional conversation context. MUST follow alternating user/assistant pattern.
                 
                 IMPORTANT: Messages must alternate between user and assistant roles.
                 First message MUST be from user. Last message before query MUST be from assistant.
                 
                 Example format:
                 [
                     {"role": "user", "content": "What is machine learning?"},
                     {"role": "assistant", "content": "Machine learning is..."},
                     {"role": "user", "content": "Tell me more about neural networks"},
                     {"role": "assistant", "content": "Neural networks are..."}
                 ]
                 
                 DO NOT send only assistant messages or consecutive same-role messages.
    
    Returns:
        Dictionary with content and citations
    """
    try:
        client = get_perplexity_client()
        
        # Prepare messages
        if messages is None:
            messages = []
        
        # Add the current query
        messages.append({"role": "user", "content": query})
        
        # Get tool configuration
        config = TOOL_CONFIGS["large"]
        
        # Log warning about potential timeout
        logger.warning(f"Starting deep research query - this may take 10-30 minutes")
        
        # Make API request
        response = client.chat_completion(messages=messages, **config)
        
        # Format and return response
        formatted_response = client.format_response(response)
        
        # Log if fallback was used
        if "fallback" in str(response.get("error", "")).lower():
            logger.info("perplexity_large: Fallback API key was used")
        
        return formatted_response
        
    except Exception as e:
        logger.exception("Error in perplexity_large")
        return {
            "error": "tool_error", 
            "message": f"Failed to process query: {str(e)}"
        }


def main():
    """Main entry point for the MCP server."""
    try:
        # Validate environment and initialize client manager
        client = get_perplexity_client()
        
        logger.info("Starting Perplexity MCP server...")
        logger.info("Available tools: perplexity_small, perplexity_medium, perplexity_large")
        
        # Log multi-key configuration
        status = client.get_key_status()
        logger.info(f"Multi-key configuration: {status['total_keys']} keys total, {status['available_keys']} available")
        
        if status['total_keys'] > 1:
            logger.info("Multi-key failover enabled - automatic key rotation on exhaustion")
        else:
            logger.info("Single key mode - no automatic failover")
        
        # Log client caching
        logger.info(f"Client caching enabled - TTL: {CLIENT_CACHE_TTL} seconds")
        
        # Run the MCP server with stdio transport (required for Claude Desktop)
        mcp.run(transport="stdio")
        
    except Exception as e:
        logger.error(f"Failed to start server: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()