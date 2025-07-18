#!/usr/bin/env python3
"""
Simple client test functions for individual testing.

Usage:
    uv run python tests/tests.py small   # Test small tool (sonar-pro)
    uv run python tests/tests.py medium  # Test medium tool (sonar-reasoning-pro)
    uv run python tests/tests.py large   # Test large tool (sonar-deep-research)
    uv run python tests/tests.py keys    # Test key management and rotation
"""

import os
import sys
import json
from datetime import datetime
from typing import Dict, Any

# Add parent directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from client import PerplexityClient
from config import TOOL_CONFIGS


def save_results_to_file(test_type: str, query: str, raw_response: Dict[str, Any], formatted_response: Dict[str, Any]):
    """Save raw and formatted responses to files."""
    # Create test_logs directory if it doesn't exist
    results_dir = "test/test_logs"
    os.makedirs(results_dir, exist_ok=True)
    
    # Generate timestamp for unique filenames
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Create filename
    filename = f"{test_type}_test_{timestamp}.txt"
    filepath = os.path.join(results_dir, filename)
    
    # Write results to file
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"PERPLEXITY {test_type.upper()} TOOL TEST RESULTS\n")
        f.write("=" * 60 + "\n")
        f.write(f"Timestamp: {datetime.now().isoformat()}\n")
        f.write(f"Test Type: {test_type}\n")
        f.write(f"Query: {query}\n")
        f.write("=" * 60 + "\n\n")
        
        f.write("RAW API RESPONSE:\n")
        f.write("-" * 30 + "\n")
        f.write(json.dumps(raw_response, indent=2, ensure_ascii=False))
        f.write("\n\n")
        
        f.write("FORMATTED RESPONSE:\n")
        f.write("-" * 30 + "\n")
        f.write(json.dumps(formatted_response, indent=2, ensure_ascii=False))
        f.write("\n\n")
        
        f.write("ANALYSIS:\n")
        f.write("-" * 30 + "\n")
        if "error" not in formatted_response:
            f.write(f"Content length: {len(formatted_response.get('content', ''))} characters\n")
            f.write(f"Citations count: {len(formatted_response.get('citations', []))}\n")
            
            # Extract model and usage info from raw response for analysis
            if "model" in raw_response:
                f.write(f"Model used: {raw_response['model']}\n")
            if "usage" in raw_response and raw_response["usage"]:
                usage = raw_response["usage"]
                f.write(f"Total tokens: {usage.get('total_tokens', 'unknown')}\n")
                if "reasoning_tokens" in usage:
                    f.write(f"Reasoning tokens: {usage['reasoning_tokens']}\n")
        else:
            f.write(f"ERROR: {formatted_response['error']}\n")
            f.write(f"Message: {formatted_response.get('message', 'No message')}\n")
    
    print(f"📁 Results saved to: {filepath}")
    return filepath


def test_small_tool():
    """Test perplexity_small configuration (sonar-pro)."""
    print("🔍 Testing Small Tool (sonar-pro)")
    print("="*50)
    
    try:
        client = PerplexityClient()
        config = TOOL_CONFIGS["small"]
        
        query = "What is Python programming language?"
        messages = [{"role": "user", "content": query}]
        
        print(f"Model: {config['model']}")
        print(f"Query: {query}")
        print("Making API request...")
        
        raw_response = client.chat_completion(messages=messages, **config)
        formatted_response = client.format_response(raw_response)
        
        # Save to file
        save_results_to_file("small", query, raw_response, formatted_response)
        
        # Check for errors
        if "error" in formatted_response:
            print(f"❌ Error: {formatted_response['error']}")
            print(f"Message: {formatted_response.get('message', 'No message')}")
            return False
        
        # Print results
        print(f"✅ Success!")
        print(f"Content length: {len(formatted_response['content'])} characters")
        print(f"Citations: {len(formatted_response['citations'])}")
        
        # Extract model and usage info from raw response for console output
        if "model" in raw_response:
            print(f"Model used: {raw_response['model']}")
        if "usage" in raw_response and raw_response["usage"]:
            usage = raw_response["usage"]
            print(f"Total tokens: {usage.get('total_tokens', 'unknown')}")
        
        # Display client key status after successful request
        print(f"\n🔑 Key Status After Request:")
        status = client.get_key_status()
        print(f"Current key index: {status['current_key_index']}")
        print(f"Available keys: {status['available_keys']}/{status['total_keys']}")
        
        print(f"\nContent preview:")
        print("-" * 30)
        preview = formatted_response['content'][:300] + "..." if len(formatted_response['content']) > 300 else formatted_response['content']
        print(preview)
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_medium_tool():
    """Test perplexity_medium configuration (sonar-reasoning-pro)."""
    print("🔍 Testing Medium Tool (sonar-reasoning-pro)")
    print("="*50)
    
    try:
        client = PerplexityClient()
        config = TOOL_CONFIGS["medium"]
        
        query = "Explain the differences between REST and GraphQL APIs"
        messages = [{"role": "user", "content": query}]
        
        print(f"Model: {config['model']}")
        print(f"Reasoning effort: {config.get('reasoning_effort', 'default')}")
        print(f"Search context: {config.get('web_search_options', {}).get('search_context_size', 'default')}")
        print(f"Query: {query}")
        print("Making API request...")
        
        raw_response = client.chat_completion(messages=messages, **config)
        formatted_response = client.format_response(raw_response)
        
        # Save to file
        save_results_to_file("medium", query, raw_response, formatted_response)
        
        # Check for errors
        if "error" in formatted_response:
            print(f"❌ Error: {formatted_response['error']}")
            print(f"Message: {formatted_response.get('message', 'No message')}")
            return False
        
        # Print results
        print(f"✅ Success!")
        print(f"Content length: {len(formatted_response['content'])} characters")
        print(f"Citations: {len(formatted_response['citations'])}")
        
        # Extract model and usage info from raw response for console output
        if "model" in raw_response:
            print(f"Model used: {raw_response['model']}")
        if "usage" in raw_response and raw_response["usage"]:
            usage = raw_response["usage"]
            print(f"Total tokens: {usage.get('total_tokens', 'unknown')}")
            if "reasoning_tokens" in usage:
                print(f"Reasoning tokens: {usage['reasoning_tokens']}")
        
        # Display client key status after successful request
        print(f"\n🔑 Key Status After Request:")
        status = client.get_key_status()
        print(f"Current key index: {status['current_key_index']}")
        print(f"Available keys: {status['available_keys']}/{status['total_keys']}")
        
        print(f"\nContent preview:")
        print("-" * 30)
        preview = formatted_response['content'][:300] + "..." if len(formatted_response['content']) > 300 else formatted_response['content']
        print(preview)
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_large_tool():
    """Test perplexity_large configuration (sonar-deep-research)."""
    print("🔍 Testing Large Tool (sonar-deep-research)")
    print("="*50)
    print("⚠️  WARNING: This may take 10-30 minutes due to deep research model")
    
    try:
        client = PerplexityClient()
        config = TOOL_CONFIGS["large"]
        
        query = "What are the latest developments in quantum computing hardware architectures?"
        messages = [{"role": "user", "content": query}]
        
        print(f"Model: {config['model']}")
        print(f"Reasoning effort: {config.get('reasoning_effort', 'default')}")
        print(f"Search context: {config.get('web_search_options', {}).get('search_context_size', 'default')}")
        print(f"Query: {query}")
        print("⏳ Making API request... (this may take a while)")
        
        raw_response = client.chat_completion(messages=messages, **config)
        formatted_response = client.format_response(raw_response)
        
        # Save to file
        save_results_to_file("large", query, raw_response, formatted_response)
        
        # Check for errors
        if "error" in formatted_response:
            print(f"❌ Error: {formatted_response['error']}")
            print(f"Message: {formatted_response.get('message', 'No message')}")
            return False
        
        # Print results
        print(f"✅ Success!")
        print(f"Content length: {len(formatted_response['content'])} characters")
        print(f"Citations: {len(formatted_response['citations'])}")
        
        # Extract model and usage info from raw response for console output
        if "model" in raw_response:
            print(f"Model used: {raw_response['model']}")
        if "usage" in raw_response and raw_response["usage"]:
            usage = raw_response["usage"]
            print(f"Total tokens: {usage.get('total_tokens', 'unknown')}")
            if "reasoning_tokens" in usage:
                print(f"Reasoning tokens: {usage['reasoning_tokens']}")
        
        # Display client key status after successful request
        print(f"\n🔑 Key Status After Request:")
        status = client.get_key_status()
        print(f"Current key index: {status['current_key_index']}")
        print(f"Available keys: {status['available_keys']}/{status['total_keys']}")
        
        print(f"\nContent preview:")
        print("-" * 30)
        preview = formatted_response['content'][:300] + "..." if len(formatted_response['content']) > 300 else formatted_response['content']
        print(preview)
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_key_management():
    """Test the multi-key management functionality."""
    print("🔍 Testing Key Management & Rotation")
    print("="*50)
    
    try:
        from config import get_all_api_keys
        client = PerplexityClient()
        
        # Display key configuration
        all_keys = get_all_api_keys()
        print(f"📋 Total API keys configured: {len(all_keys)}")
        
        for i, key in enumerate(all_keys):
            print(f"  Key {i}: {key[:10]}...{key[-4:]}")
        
        # Display client status
        status = client.get_key_status()
        print(f"\n📊 Client Status:")
        print(f"  Total keys: {status['total_keys']}")
        print(f"  Active keys: {status['active_keys']}")
        print(f"  Available keys: {status['available_keys']}")
        print(f"  Current key index: {status['current_key_index']}")
        
        # Display individual key states
        print(f"\n🔑 Individual Key States:")
        for key_info in status['keys']:
            print(f"  Key {key_info['index']}: {key_info['key_prefix']}")
            print(f"    Active: {key_info['is_active']}")
            print(f"    Available: {key_info['is_available']}")
            print(f"    Failure count: {key_info['failure_count']}")
            if key_info['last_success']:
                print(f"    Last success: {datetime.fromtimestamp(key_info['last_success']).strftime('%Y-%m-%d %H:%M:%S')}")
            if key_info['last_failure']:
                print(f"    Last failure: {datetime.fromtimestamp(key_info['last_failure']).strftime('%Y-%m-%d %H:%M:%S')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Key management test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main function to run individual tests."""
    
    # Check environment first
    try:
        from config import get_api_key, get_all_api_keys
        api_key = get_api_key()
        all_keys = get_all_api_keys()
        print(f"🔑 Primary API Key: {api_key[:10]}...{api_key[-4:]}")
        print(f"🔑 Total keys configured: {len(all_keys)}")
        
        if len(all_keys) > 1:
            print("🔄 Multi-key rotation enabled")
        else:
            print("⚠️  Single key mode - no backup keys")
        print()
        
    except Exception as e:
        print(f"❌ Environment setup error: {str(e)}")
        print("Please make sure PERPLEXITY_API_KEY is set in your .env file")
        return False
    
    # Check command line argument
    if len(sys.argv) != 2:
        print("Usage: python tests.py [small|medium|large|keys]")
        return False
    
    test_type = sys.argv[1].lower()
    
    if test_type == "small":
        success = test_small_tool()
    elif test_type == "medium":
        success = test_medium_tool()
    elif test_type == "large":
        success = test_large_tool()
    elif test_type == "keys":
        success = test_key_management()
    else:
        print("Invalid test type. Use: small, medium, large, or keys")
        return False
    
    print(f"\n{'✅ Test completed successfully!' if success else '❌ Test failed!'}")
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)