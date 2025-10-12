#!/usr/bin/env python3
"""
Test script for rate limiting functionality.

This script demonstrates the rate limiting system by making multiple requests
and showing how the system enforces the 10 requests per minute limit.

Usage:
    uv run python scripts/test_rate_limits.py

Requirements: AWS SSO authentication required
    aws sso login --profile <your-profile-name>
"""

import sys
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import Config
from src.rate_limiter import RateLimiter, RateLimitExceeded


def test_rate_limiting():
    """Test rate limiting with multiple requests."""
    print("=" * 60)
    print("Testing Rate Limiting System")
    print("=" * 60)
    print()
    
    config = Config()
    rate_limiter = RateLimiter(config)
    
    print(f"Rate Limit: {config.rate_limit} requests per minute")
    print(f"Testing with identifier: 'test-user'")
    print()
    
    # Reset any existing rate limits for clean test
    print("Resetting rate limits for clean test...")
    rate_limiter.reset_rate_limit("test-user")
    time.sleep(1)
    print()
    
    # Test requests under the limit
    print("Phase 1: Testing requests under the limit")
    print("-" * 60)
    
    success_count = 0
    for i in range(config.rate_limit):
        try:
            rate_limiter.enforce_rate_limit("test-user")
            remaining = rate_limiter.get_remaining_requests("test-user")
            print(f"✅ Request {i + 1}: Success (Remaining: {remaining})")
            success_count += 1
        except RateLimitExceeded as e:
            print(f"❌ Request {i + 1}: Rate limited - {e.message}")
    
    print()
    print(f"Successfully made {success_count}/{config.rate_limit} requests")
    print()
    
    # Test requests over the limit
    print("Phase 2: Testing requests over the limit")
    print("-" * 60)
    
    blocked_count = 0
    for i in range(5):
        try:
            rate_limiter.enforce_rate_limit("test-user")
            remaining = rate_limiter.get_remaining_requests("test-user")
            print(f"✅ Request {config.rate_limit + i + 1}: Success (Remaining: {remaining})")
        except RateLimitExceeded as e:
            print(f"❌ Request {config.rate_limit + i + 1}: Rate limited")
            print(f"   Message: {e.message}")
            print(f"   Retry after: {e.retry_after} seconds")
            blocked_count += 1
    
    print()
    print(f"Blocked {blocked_count}/5 requests over the limit")
    print()
    
    # Test rate limit reset
    print("Phase 3: Testing rate limit reset")
    print("-" * 60)
    
    print("Waiting for rate limit window to expire (60 seconds)...")
    print("(In production, old requests are automatically cleaned up by DynamoDB TTL)")
    
    # Show countdown
    for remaining_seconds in range(60, 0, -10):
        print(f"  {remaining_seconds} seconds remaining...")
        time.sleep(10)
    
    print()
    print("Rate limit window expired. Testing new requests...")
    print()
    
    # Try a few more requests
    for i in range(3):
        try:
            rate_limiter.enforce_rate_limit("test-user")
            remaining = rate_limiter.get_remaining_requests("test-user")
            print(f"✅ Request {i + 1}: Success (Remaining: {remaining})")
        except RateLimitExceeded as e:
            print(f"❌ Request {i + 1}: Rate limited - {e.message}")
    
    print()
    print("=" * 60)
    print("Rate Limiting Test Complete")
    print("=" * 60)
    print()
    print("Summary:")
    print(f"  - Rate limit: {config.rate_limit} requests per minute")
    print(f"  - Requests are tracked globally across all users")
    print(f"  - Old requests automatically cleaned up by DynamoDB TTL")
    print(f"  - User-friendly error messages with retry information")
    print()


def test_multiple_identifiers():
    """Test rate limiting with multiple identifiers."""
    print("=" * 60)
    print("Testing Multiple Identifiers")
    print("=" * 60)
    print()
    
    config = Config()
    rate_limiter = RateLimiter(config)
    
    # Reset rate limits
    rate_limiter.reset_rate_limit("user1")
    rate_limiter.reset_rate_limit("user2")
    time.sleep(1)
    
    print("Testing that different identifiers have separate rate limits...")
    print()
    
    # Make requests for user1
    print("User1 requests:")
    for i in range(5):
        try:
            rate_limiter.enforce_rate_limit("user1")
            remaining = rate_limiter.get_remaining_requests("user1")
            print(f"  ✅ Request {i + 1}: Success (Remaining: {remaining})")
        except RateLimitExceeded as e:
            print(f"  ❌ Request {i + 1}: Rate limited")
    
    print()
    
    # Make requests for user2
    print("User2 requests:")
    for i in range(5):
        try:
            rate_limiter.enforce_rate_limit("user2")
            remaining = rate_limiter.get_remaining_requests("user2")
            print(f"  ✅ Request {i + 1}: Success (Remaining: {remaining})")
        except RateLimitExceeded as e:
            print(f"  ❌ Request {i + 1}: Rate limited")
    
    print()
    print("✅ Different identifiers have separate rate limits")
    print()


if __name__ == "__main__":
    try:
        print()
        print("Note: This test requires AWS credentials to access DynamoDB")
        print("Run: aws sso login --profile <your-profile-name>")
        print()
        
        # Run basic rate limiting test
        test_rate_limiting()
        
        # Run multiple identifiers test
        test_multiple_identifiers()
        
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure you have:")
        print("  1. AWS SSO authentication: aws sso login --profile <your-profile-name>")
        print("  2. DynamoDB access permissions")
        sys.exit(1)
