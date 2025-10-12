"""
Global rate limiting system using DynamoDB with TTL for automatic cleanup.

This module implements a simple, global rate limiting system that:
- Limits queries to 10 per minute across all users
- Uses DynamoDB for distributed rate limiting
- Automatically cleans up old records using TTL
- Provides user-friendly error messages

Requirements: 8.9, 8.10
"""

import time
from typing import Optional, Tuple

import boto3
from botocore.exceptions import ClientError

from src.config import Config


class RateLimitExceeded(Exception):
    """Exception raised when rate limit is exceeded."""

    def __init__(self, message: str, retry_after: int):
        self.message = message
        self.retry_after = retry_after
        super().__init__(self.message)


class RateLimiter:
    """
    Global rate limiter using DynamoDB with TTL for automatic cleanup.

    Implements a sliding window rate limiting algorithm:
    - Tracks requests in a time window (60 seconds)
    - Automatically expires old records using DynamoDB TTL
    - Provides clear error messages when limits are exceeded
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize rate limiter.

        Args:
            config: Configuration object (uses default if not provided)
        """
        self.config = config or Config()
        self.dynamodb = boto3.resource("dynamodb", region_name=self.config.aws_region)
        self.table_name = self.config.rate_limits_table_name
        self.table = None
        self._ensure_table_exists()

    def _ensure_table_exists(self):
        """Ensure the RateLimits table exists (for local testing)."""
        try:
            self.table = self.dynamodb.Table(self.table_name)
            # Try to load table to verify it exists
            self.table.load()
        except ClientError as e:
            if e.response["Error"]["Code"] == "ResourceNotFoundException":
                # Table doesn't exist - will be created by CDK in production
                # For local testing, we'll create it
                self._create_table()
            else:
                raise

    def _create_table(self):
        """Create RateLimits table for local testing."""
        try:
            self.table = self.dynamodb.create_table(
                TableName=self.table_name,
                KeySchema=[
                    {"AttributeName": "request_id", "KeyType": "HASH"},  # Partition key
                ],
                AttributeDefinitions=[
                    {"AttributeName": "request_id", "AttributeType": "S"},
                ],
                BillingMode="PAY_PER_REQUEST",
            )
            # Wait for table to be created
            self.table.wait_until_exists()

            # Enable TTL on the expiration field
            dynamodb_client = boto3.client(
                "dynamodb", region_name=self.config.aws_region
            )
            dynamodb_client.update_time_to_live(
                TableName=self.table_name,
                TimeToLiveSpecification={"Enabled": True, "AttributeName": "ttl"},
            )
        except ClientError as e:
            # Table might already exist from another process
            if e.response["Error"]["Code"] != "ResourceInUseException":
                raise
            self.table = self.dynamodb.Table(self.table_name)

    def check_rate_limit(
        self, identifier: str = "global"
    ) -> Tuple[bool, Optional[int]]:
        """
        Check if rate limit has been exceeded.

        Args:
            identifier: Identifier for rate limiting (default: "global" for global limit)

        Returns:
            Tuple of (allowed, retry_after_seconds)
            - allowed: True if request is allowed, False if rate limited
            - retry_after_seconds: Seconds until rate limit resets (None if allowed)
        """
        current_time = int(time.time())
        window_start = current_time - 60  # 60 second window

        try:
            # Query recent requests in the time window
            response = self.table.scan(
                FilterExpression="begins_with(request_id, :prefix) AND #ts >= :window_start",
                ExpressionAttributeNames={"#ts": "timestamp"},
                ExpressionAttributeValues={
                    ":prefix": f"{identifier}#",
                    ":window_start": window_start,
                },
            )

            request_count = response.get("Count", 0)

            # Check if limit exceeded
            if request_count >= self.config.rate_limit:
                # Find oldest request to calculate retry_after
                oldest_timestamp = min(
                    item["timestamp"] for item in response.get("Items", [])
                )
                retry_after = max(1, oldest_timestamp + 60 - current_time)
                return False, retry_after

            return True, None

        except ClientError as e:
            # Log error but allow request (fail open)
            print(f"Rate limit check error: {e}")
            return True, None

    def record_request(self, identifier: str = "global") -> None:
        """
        Record a request for rate limiting.

        Args:
            identifier: Identifier for rate limiting (default: "global" for global limit)
        """
        current_time = int(time.time())
        request_id = f"{identifier}#{current_time}#{id(self)}"

        try:
            self.table.put_item(
                Item={
                    "request_id": request_id,
                    "timestamp": current_time,
                    "ttl": current_time + 120,  # TTL 2 minutes (cleanup after window)
                    "identifier": identifier,
                }
            )
        except ClientError as e:
            # Log error but don't fail the request
            print(f"Failed to record request: {e}")

    def enforce_rate_limit(self, identifier: str = "global") -> None:
        """
        Enforce rate limit - raises exception if limit exceeded.

        Args:
            identifier: Identifier for rate limiting (default: "global" for global limit)

        Raises:
            RateLimitExceeded: If rate limit has been exceeded
        """
        allowed, retry_after = self.check_rate_limit(identifier)

        if not allowed:
            message = (
                f"Rate limit exceeded. You have made too many requests. "
                f"Please wait {retry_after} seconds before trying again. "
                f"(Limit: {self.config.rate_limit} requests per minute)"
            )
            raise RateLimitExceeded(message, retry_after)

        # Record this request
        self.record_request(identifier)

    def get_remaining_requests(self, identifier: str = "global") -> int:
        """
        Get number of remaining requests in current window.

        Args:
            identifier: Identifier for rate limiting (default: "global" for global limit)

        Returns:
            Number of remaining requests allowed
        """
        current_time = int(time.time())
        window_start = current_time - 60

        try:
            response = self.table.scan(
                FilterExpression="begins_with(request_id, :prefix) AND #ts >= :window_start",
                ExpressionAttributeNames={"#ts": "timestamp"},
                ExpressionAttributeValues={
                    ":prefix": f"{identifier}#",
                    ":window_start": window_start,
                },
            )

            request_count = response.get("Count", 0)
            return max(0, self.config.rate_limit - request_count)

        except ClientError as e:
            print(f"Error getting remaining requests: {e}")
            return self.config.rate_limit  # Return full limit on error

    def reset_rate_limit(self, identifier: str = "global") -> None:
        """
        Reset rate limit for an identifier (for testing/admin purposes).

        Args:
            identifier: Identifier to reset
        """
        try:
            # Scan and delete all items for this identifier
            response = self.table.scan(
                FilterExpression="begins_with(request_id, :prefix)",
                ExpressionAttributeValues={":prefix": f"{identifier}#"},
            )

            for item in response.get("Items", []):
                self.table.delete_item(Key={"request_id": item["request_id"]})

        except ClientError as e:
            print(f"Error resetting rate limit: {e}")
