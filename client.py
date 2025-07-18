"""Perplexity API client for MCP integration."""

import logging
import re
import sys
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Any

import httpx

from config import (
    PERPLEXITY_BASE_URL, 
    PERPLEXITY_TIMEOUT, 
    KEY_RETRY_COOLDOWN,
    MAX_RETRIES_PER_KEY,
    get_api_key, 
    get_fallback_api_key,
    get_second_backup_api_key,
    get_all_api_keys
)

# Configure logging to stderr
logger = logging.getLogger(__name__)


@dataclass
class KeyState:
    """Tracks the state of an API key."""
    key: str
    is_active: bool = True
    failure_count: int = 0
    last_failure_time: Optional[float] = None
    last_success_time: Optional[float] = None
    
    def is_available(self) -> bool:
        """Check if the key is available for use."""
        if not self.is_active:
            return False
        
        # If key has failed, check if cooldown period has passed
        if self.last_failure_time and self.failure_count >= MAX_RETRIES_PER_KEY:
            time_since_failure = time.time() - self.last_failure_time
            if time_since_failure < KEY_RETRY_COOLDOWN:
                return False
        
        return True
    
    def mark_success(self):
        """Mark a successful request with this key."""
        self.failure_count = 0
        self.last_failure_time = None
        self.last_success_time = time.time()
        self.is_active = True
    
    def mark_failure(self):
        """Mark a failed request with this key."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        # Deactivate if too many failures
        if self.failure_count >= MAX_RETRIES_PER_KEY:
            self.is_active = False


class PerplexityClient:
    """Client for interacting with Perplexity API."""
    
    def __init__(self):
        """Initialize the Perplexity client with multi-key support."""
        # Initialize key states for all available keys
        api_keys = get_all_api_keys()
        self.key_states = [KeyState(key=key) for key in api_keys]
        
        # API configuration
        self.base_url = PERPLEXITY_BASE_URL
        self.timeout = PERPLEXITY_TIMEOUT
        
        # Current key tracking
        self.current_key_index = 0
        
        # Log initialization
        logger.info(f"Client initialized with {len(self.key_states)} API key(s)")
        if len(self.key_states) > 1:
            logger.info(f"Backup keys available: {len(self.key_states) - 1}")
        else:
            logger.info("No backup keys configured")
    
    def _get_next_available_key(self) -> Optional[KeyState]:
        """Get the next available key for making requests."""
        for i in range(len(self.key_states)):
            key_state = self.key_states[i]
            if key_state.is_available():
                self.current_key_index = i
                return key_state
        return None
    
    def _get_current_key_state(self) -> Optional[KeyState]:
        """Get the current key state."""
        if 0 <= self.current_key_index < len(self.key_states):
            return self.key_states[self.current_key_index]
        return None
    
    def _create_headers(self, key: str) -> Dict[str, str]:
        """Create headers with the specified API key."""
        return {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json"
        }
    
    def reset_key_states(self):
        """Reset all key states to active (useful for recovery)."""
        for key_state in self.key_states:
            key_state.is_active = True
            key_state.failure_count = 0
            key_state.last_failure_time = None
        self.current_key_index = 0
        logger.info("All key states reset to active")
    
    def get_key_status(self) -> Dict[str, Any]:
        """Get status information about all keys."""
        status = {
            "total_keys": len(self.key_states),
            "active_keys": sum(1 for ks in self.key_states if ks.is_active),
            "available_keys": sum(1 for ks in self.key_states if ks.is_available()),
            "current_key_index": self.current_key_index,
            "keys": []
        }
        
        for i, key_state in enumerate(self.key_states):
            key_info = {
                "index": i,
                "key_prefix": key_state.key[:8] + "..." if len(key_state.key) > 8 else key_state.key,
                "is_active": key_state.is_active,
                "is_available": key_state.is_available(),
                "failure_count": key_state.failure_count,
                "last_success": key_state.last_success_time,
                "last_failure": key_state.last_failure_time
            }
            status["keys"].append(key_info)
        
        return status
    
    @property
    def fallback_api_key(self) -> Optional[str]:
        """Backward compatibility property for fallback key."""
        return self.key_states[1].key if len(self.key_states) > 1 else None
    
    def _is_resource_exhaustion_error(self, response: httpx.Response) -> bool:
        """
        Check if the error indicates resource exhaustion or rate limiting.
        
        Args:
            response: HTTP response object from the failed request
            
        Returns:
            bool: True if this error should trigger fallback key usage
        """
        # Check for specific status codes that indicate resource exhaustion or auth issues
        if response.status_code == 401:
            # All 401 errors should trigger fallback (could be invalid key, expired credits, etc.)
            return True
            
        elif response.status_code == 429:
            # Rate limit exceeded
            return True
            
        elif response.status_code == 403:
            # Permission/access denied (could be quota related)
            return True
            
        return False
    
    def _retry_with_next_key(self, payload: Dict[str, Any], failed_key_index: int) -> Dict[str, Any]:
        """
        Retry the request with the next available API key.
        
        Args:
            payload: The request payload to retry
            failed_key_index: Index of the key that failed
            
        Returns:
            Dict containing the API response or error
        """
        # Mark the failed key
        if 0 <= failed_key_index < len(self.key_states):
            self.key_states[failed_key_index].mark_failure()
            logger.info(f"Marked key {failed_key_index} as failed (failure count: {self.key_states[failed_key_index].failure_count})")
        
        # Find next available key
        next_key_state = self._get_next_available_key()
        if not next_key_state:
            # No more keys available
            available_keys = sum(1 for ks in self.key_states if ks.is_available())
            return {
                "error": "all_keys_exhausted",
                "message": f"All {len(self.key_states)} API keys have been exhausted or are in cooldown. Available keys: {available_keys}"
            }
        
        logger.info(f"Retrying with key {self.current_key_index} (backup key)")
        
        # Create headers with next key
        headers = self._create_headers(next_key_state.key)
        
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload
                )
                
                # Check for HTTP errors
                response.raise_for_status()
                
                # Parse response
                result = response.json()
                
                # Mark success for the current key
                next_key_state.mark_success()
                logger.info(f"Backup key {self.current_key_index} request successful")
                
                if "usage" in result:
                    usage = result["usage"]
                    logger.info(f"Backup usage - Prompt: {usage.get('prompt_tokens', 0)}, "
                              f"Completion: {usage.get('completion_tokens', 0)}, "
                              f"Total: {usage.get('total_tokens', 0)}")
                
                return result
                
        except httpx.HTTPStatusError as e:
            logger.error(f"Key {self.current_key_index} failed: HTTP {e.response.status_code}")
            logger.error(f"Response: {e.response.text}")
            
            # Check if this is also a resource exhaustion error
            if self._is_resource_exhaustion_error(e.response):
                # Recursively try the next key
                return self._retry_with_next_key(payload, self.current_key_index)
            else:
                # Non-resource error, return the error
                return {
                    "error": f"backup_failed_http_{e.response.status_code}",
                    "message": f"Backup key failed with non-resource error: {e.response.text}"
                }
            
        except httpx.TimeoutException:
            logger.error(f"Backup key {self.current_key_index} request timeout after {self.timeout} seconds")
            return {
                "error": "backup_timeout",
                "message": f"Backup API request timed out after {self.timeout} seconds"
            }
            
        except Exception as e:
            logger.exception("Unexpected error in backup request")
            return {
                "error": "backup_unexpected_error",
                "message": f"Unexpected error with backup key: {str(e)}"
            }
    
    def chat_completion(self, messages: List[Dict[str, str]], model: str, **kwargs) -> Dict[str, Any]:
        """
        Send a chat completion request to Perplexity API with multi-key support.
        
        Args:
            messages: List of message objects with role and content
            model: Model name (e.g., "sonar-pro", "sonar-reasoning-pro", "sonar-deep-research")
            **kwargs: Additional parameters for the API request
            
        Returns:
            Dict containing the API response
        """
        try:
            # Prepare request payload
            payload = {
                "model": model,
                "messages": messages,
                **kwargs
            }
            
            # Get the current key to use
            current_key_state = self._get_next_available_key()
            if not current_key_state:
                # No keys available
                status = self.get_key_status()
                return {
                    "error": "no_keys_available",
                    "message": f"No API keys are currently available. Status: {status['available_keys']}/{status['total_keys']} keys available"
                }
            
            # Log request details to stderr
            logger.info(f"Making request to Perplexity API with model: {model}")
            logger.info(f"Using key index: {self.current_key_index}")
            logger.debug(f"Request payload: {payload}")
            
            # Create headers with current key
            headers = self._create_headers(current_key_state.key)
            
            # Make the API request
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload
                )
                
                # Check for HTTP errors
                response.raise_for_status()
                
                # Parse response
                result = response.json()
                
                # Mark success for the current key
                current_key_state.mark_success()
                
                # Log response details to stderr
                logger.info(f"Received response from Perplexity API")
                if "usage" in result:
                    usage = result["usage"]
                    logger.info(f"Token usage - Prompt: {usage.get('prompt_tokens', 0)}, "
                              f"Completion: {usage.get('completion_tokens', 0)}, "
                              f"Total: {usage.get('total_tokens', 0)}")
                
                return result
                
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error from Perplexity API: {e.response.status_code}")
            logger.error(f"Response content: {e.response.text}")
            
            # Check if this is a resource exhaustion error that should trigger key rotation
            if self._is_resource_exhaustion_error(e.response):
                logger.info("Resource exhaustion detected, attempting key rotation")
                return self._retry_with_next_key(payload, self.current_key_index)
            
            # Return original error for non-resource exhaustion cases
            return {
                "error": f"HTTP {e.response.status_code}",
                "message": f"API request failed: {e.response.text}"
            }
            
        except httpx.TimeoutException:
            logger.error(f"Request timeout after {self.timeout} seconds")
            return {
                "error": "timeout",
                "message": f"Request timed out after {self.timeout} seconds"
            }
            
        except Exception as e:
            logger.exception("Unexpected error in chat_completion")
            return {
                "error": "unexpected_error",
                "message": f"Unexpected error: {str(e)}"
            }
    
    def format_response(self, api_response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format API response for MCP tool return.
        
        Args:
            api_response: Raw API response from Perplexity
            
        Returns:
            Formatted response for MCP tool with only content and citations
        """
        # Handle error responses
        if "error" in api_response:
            return api_response
        
        try:
            # Extract main content
            content = ""
            if "choices" in api_response and api_response["choices"]:
                content = api_response["choices"][0]["message"]["content"]
                
                # Remove <think>...</think> sections for reasoning models
                # This removes the thinking tokens that appear in medium/large responses
                content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL)
                
                # Clean up any extra whitespace left after removing think tags
                content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
                content = content.strip()
            
            # Format response - only include content and citations
            formatted = {
                "content": content,
                "citations": api_response.get("citations", [])
            }
            
            return formatted
            
        except Exception as e:
            logger.exception("Error formatting API response")
            return {
                "error": "format_error",
                "message": f"Failed to format response: {str(e)}"
            }