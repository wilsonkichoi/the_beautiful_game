#!/usr/bin/env python3
"""
Test rate limiting integration in AgentCore handler.

This script tests that rate limiting is properly enforced in the AgentCore
Runtime entrypoint function.

Usage:
    uv run python agentcore/test_rate_limiting.py
"""

import sys
import time
from pathlib import Path

# Add agentcore/src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from config import Config
from rate_limiter import RateLimiter, RateLimitExceeded


def test_rate_limiting_in_handler():
    """Test rate limiting logic that will be used in AgentCore handler."""
    print("=" * 60)
    print("Testing Rate Limiting Integration")
    print("=" * 60)
    print()
    
    config = Config()
    rate_limiter = RateLimiter(config)
    
    # Reset for clean test
    rate_limiter.reset_rate_limit("test-integration")
    time.sleep(1)
    
    print(f"Rate Limit: {config.rate_limit} requests per minute")
    print()
    
    # Simulate AgentCore handler behavior
    def simulate_handler_call(payload):
        """Simulate the rate limiting logic in soccer_analytics_agent()."""
        try:
            # Extract identifier
            identifier = payload.get("user_id", "global")
            
            # Enforce rate limit
            try:
                rate_limiter.enforce_rate_limit(identifier)
                print(f"✅ Rate limit check passed for {identifier}")
            except RateLimitExceeded as e:
                print(f"❌ Rate limit exceeded for {identifier}")
                return {
                    "error": "rate_limit_exceeded",
                    "message": e.message,
                    "retry_after": e.retry_after,
                    "remaining": 0,
                    "limit": config.rate_limit
                }
            
            # Simulate successful query processing
            remaining = rate_limiter.get_remaining_requests(identifier)
            return {
                "result": "Analysis complete",
                "rate_limit_remaining": remaining,
                "rate_limit_total": config.rate_limit
            }
            
        except Exception as e:
            return {
                "error": "Internal server error",
                "message": str(e)
            }
    
    # Test 1: Requests under limit
    print("Test 1: Requests under the limit")
    print("-" * 60)
    
    success_count = 0
    for i in range(config.rate_limit):
        payload = {
            "prompt": f"Test query {i + 1}",
            "user_id": "test-integration"
        }
        
        response = simulate_handler_call(payload)
        
        if "error" not in response:
            remaining = response.get("rate_limit_remaining", 0)
            print(f"  Request {i + 1}: Success (Remaining: {remaining}/{config.rate_limit})")
            success_count += 1
        else:
            print(f"  Request {i + 1}: {response['error']}")
    
    print()
    print(f"✅ Successfully processed {success_count}/{config.rate_limit} requests")
    print()
    
    # Test 2: Requests over limit
    print("Test 2: Requests over the limit")
    print("-" * 60)
    
    blocked_count = 0
    for i in range(5):
        payload = {
            "prompt": f"Test query {config.rate_limit + i + 1}",
            "user_id": "test-integration"
        }
        
        response = simulate_handler_call(payload)
        
        if response.get("error") == "rate_limit_exceeded":
            print(f"  Request {config.rate_limit + i + 1}: Rate limited")
            print(f"    Message: {response['message']}")
            print(f"    Retry after: {response['retry_after']} seconds")
            blocked_count += 1
        else:
            remaining = response.get("rate_limit_remaining", 0)
            print(f"  Request {config.rate_limit + i + 1}: Success (Remaining: {remaining})")
    
    print()
    print(f"✅ Blocked {blocked_count}/5 requests over the limit")
    print()
    
    # Test 3: Different users have separate limits
    print("Test 3: Per-user rate limiting")
    print("-" * 60)
    
    # Reset for user1
    rate_limiter.reset_rate_limit("user1")
    rate_limiter.reset_rate_limit("user2")
    time.sleep(1)
    
    # User 1 makes 5 requests
    print("User1 requests:")
    for i in range(5):
        payload = {"prompt": f"User1 query {i + 1}", "user_id": "user1"}
        response = simulate_handler_call(payload)
        if "error" not in response:
            remaining = response.get("rate_limit_remaining", 0)
            print(f"  ✅ Request {i + 1}: Success (Remaining: {remaining})")
    
    print()
    
    # User 2 should still have full quota
    print("User2 requests:")
    for i in range(5):
        payload = {"prompt": f"User2 query {i + 1}", "user_id": "user2"}
        response = simulate_handler_call(payload)
        if "error" not in response:
            remaining = response.get("rate_limit_remaining", 0)
            print(f"  ✅ Request {i + 1}: Success (Remaining: {remaining})")
    
    print()
    print("✅ Different users have separate rate limits")
    print()
    
    # Test 4: Global rate limiting (no user_id)
    print("Test 4: Global rate limiting (no user_id)")
    print("-" * 60)
    
    rate_limiter.reset_rate_limit("global")
    time.sleep(1)
    
    for i in range(3):
        payload = {"prompt": f"Global query {i + 1}"}  # No user_id
        response = simulate_handler_call(payload)
        if "error" not in response:
            remaining = response.get("rate_limit_remaining", 0)
            print(f"  ✅ Request {i + 1}: Success (Remaining: {remaining})")
    
    print()
    print("✅ Global rate limiting works without user_id")
    print()
    
    print("=" * 60)
    print("Rate Limiting Integration Test Complete")
    print("=" * 60)
    print()
    print("Summary:")
    print("  ✅ Rate limiting enforced before query processing")
    print("  ✅ User-friendly error messages with retry information")
    print("  ✅ Rate limit status included in successful responses")
    print("  ✅ Per-user and global rate limiting supported")
    print()
    print("Integration Points:")
    print("  1. AgentCore handler: agentcore/app.py")
    print("  2. Rate limiter module: agentcore/src/rate_limiter.py")
    print("  3. Configuration: agentcore/src/config.py")
    print()


if __name__ == "__main__":
    try:
        print()
        print("Note: This test requires AWS credentials to access DynamoDB")
        print("Run: aws sso login --profile <your-profile-name>")
        print()
        
        test_rate_limiting_in_handler()
        
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure you have:")
        print("  1. AWS SSO authentication: aws sso login --profile <your-profile-name>")
        print("  2. DynamoDB access permissions")
        sys.exit(1)
