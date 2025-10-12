"""
Tests for rate limiting system.

Requirements: 8.9, 8.10
"""

import time
from unittest.mock import MagicMock, patch
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

import pytest

from src.config import Config
from src.rate_limiter import RateLimiter, RateLimitExceeded


class TestRateLimiter:
    """Test suite for RateLimiter class."""

    @pytest.fixture
    def mock_dynamodb(self):
        """Mock DynamoDB for testing."""
        with patch("src.rate_limiter.boto3") as mock_boto3:
            mock_table = MagicMock()
            mock_resource = MagicMock()
            mock_resource.Table.return_value = mock_table
            mock_boto3.resource.return_value = mock_resource

            # Mock table.load() to succeed
            mock_table.load.return_value = None

            yield mock_table

    @pytest.fixture
    def rate_limiter(self, mock_dynamodb):
        """Create rate limiter with mocked DynamoDB."""
        config = Config()
        limiter = RateLimiter(config)
        limiter.table = mock_dynamodb
        return limiter

    def test_check_rate_limit_allows_requests_under_limit(
        self, rate_limiter, mock_dynamodb
    ):
        """Test that requests under the limit are allowed."""
        # Mock scan to return 5 requests (under limit of 10)
        mock_dynamodb.scan.return_value = {
            "Count": 5,
            "Items": [
                {
                    "request_id": f"global#{int(time.time())}#{i}",
                    "timestamp": int(time.time()),
                }
                for i in range(5)
            ],
        }

        allowed, retry_after = rate_limiter.check_rate_limit("global")

        assert allowed is True
        assert retry_after is None

    def test_check_rate_limit_blocks_requests_over_limit(
        self, rate_limiter, mock_dynamodb
    ):
        """Test that requests over the limit are blocked."""
        current_time = int(time.time())
        # Mock scan to return 10 requests (at limit)
        mock_dynamodb.scan.return_value = {
            "Count": 10,
            "Items": [
                {
                    "request_id": f"global#{current_time - 30}#{i}",
                    "timestamp": current_time - 30,
                }
                for i in range(10)
            ],
        }

        allowed, retry_after = rate_limiter.check_rate_limit("global")

        assert allowed is False
        assert retry_after is not None
        assert retry_after > 0

    def test_record_request_stores_in_dynamodb(self, rate_limiter, mock_dynamodb):
        """Test that requests are recorded in DynamoDB."""
        rate_limiter.record_request("global")

        # Verify put_item was called
        mock_dynamodb.put_item.assert_called_once()
        call_args = mock_dynamodb.put_item.call_args
        item = call_args[1]["Item"]

        assert "request_id" in item
        assert "timestamp" in item
        assert "ttl" in item
        assert item["identifier"] == "global"

    def test_enforce_rate_limit_raises_exception_when_exceeded(
        self, rate_limiter, mock_dynamodb
    ):
        """Test that enforce_rate_limit raises exception when limit exceeded."""
        current_time = int(time.time())
        # Mock scan to return 10 requests (at limit)
        mock_dynamodb.scan.return_value = {
            "Count": 10,
            "Items": [
                {
                    "request_id": f"global#{current_time - 30}#{i}",
                    "timestamp": current_time - 30,
                }
                for i in range(10)
            ],
        }

        with pytest.raises(RateLimitExceeded) as exc_info:
            rate_limiter.enforce_rate_limit("global")

        assert "Rate limit exceeded" in str(exc_info.value)
        assert exc_info.value.retry_after > 0

    def test_enforce_rate_limit_allows_and_records_when_under_limit(
        self, rate_limiter, mock_dynamodb
    ):
        """Test that enforce_rate_limit allows and records request when under limit."""
        # Mock scan to return 5 requests (under limit)
        mock_dynamodb.scan.return_value = {
            "Count": 5,
            "Items": [
                {
                    "request_id": f"global#{int(time.time())}#{i}",
                    "timestamp": int(time.time()),
                }
                for i in range(5)
            ],
        }

        # Should not raise exception
        rate_limiter.enforce_rate_limit("global")

        # Verify request was recorded
        mock_dynamodb.put_item.assert_called_once()

    def test_get_remaining_requests_returns_correct_count(
        self, rate_limiter, mock_dynamodb
    ):
        """Test that get_remaining_requests returns correct count."""
        # Mock scan to return 7 requests
        mock_dynamodb.scan.return_value = {
            "Count": 7,
            "Items": [
                {
                    "request_id": f"global#{int(time.time())}#{i}",
                    "timestamp": int(time.time()),
                }
                for i in range(7)
            ],
        }

        remaining = rate_limiter.get_remaining_requests("global")

        # Should have 3 remaining (10 - 7)
        assert remaining == 3

    def test_get_remaining_requests_returns_zero_when_at_limit(
        self, rate_limiter, mock_dynamodb
    ):
        """Test that get_remaining_requests returns 0 when at limit."""
        # Mock scan to return 10 requests (at limit)
        mock_dynamodb.scan.return_value = {
            "Count": 10,
            "Items": [
                {
                    "request_id": f"global#{int(time.time())}#{i}",
                    "timestamp": int(time.time()),
                }
                for i in range(10)
            ],
        }

        remaining = rate_limiter.get_remaining_requests("global")

        assert remaining == 0

    def test_reset_rate_limit_clears_requests(self, rate_limiter, mock_dynamodb):
        """Test that reset_rate_limit clears all requests for identifier."""
        # Mock scan to return some requests
        mock_dynamodb.scan.return_value = {
            "Count": 5,
            "Items": [
                {"request_id": f"global#{int(time.time())}#{i}"} for i in range(5)
            ],
        }

        rate_limiter.reset_rate_limit("global")

        # Verify delete_item was called for each item
        assert mock_dynamodb.delete_item.call_count == 5

    def test_rate_limiter_uses_custom_identifier(self, rate_limiter, mock_dynamodb):
        """Test that rate limiter can use custom identifiers."""
        mock_dynamodb.scan.return_value = {"Count": 0, "Items": []}

        rate_limiter.enforce_rate_limit("user123")

        # Verify the identifier was used in the request_id
        call_args = mock_dynamodb.put_item.call_args
        item = call_args[1]["Item"]
        assert item["identifier"] == "user123"
        assert item["request_id"].startswith("user123#")

    def test_ttl_is_set_correctly(self, rate_limiter, mock_dynamodb):
        """Test that TTL is set to 2 minutes after timestamp."""
        current_time = int(time.time())

        with patch("src.rate_limiter.time.time", return_value=current_time):
            rate_limiter.record_request("global")

        call_args = mock_dynamodb.put_item.call_args
        item = call_args[1]["Item"]

        # TTL should be 120 seconds (2 minutes) after timestamp
        assert item["ttl"] == current_time + 120

    def test_rate_limit_exception_contains_retry_info(
        self, rate_limiter, mock_dynamodb
    ):
        """Test that RateLimitExceeded exception contains retry information."""
        current_time = int(time.time())
        mock_dynamodb.scan.return_value = {
            "Count": 10,
            "Items": [
                {
                    "request_id": f"global#{current_time - 30}#{i}",
                    "timestamp": current_time - 30,
                }
                for i in range(10)
            ],
        }

        with pytest.raises(RateLimitExceeded) as exc_info:
            rate_limiter.enforce_rate_limit("global")

        exception = exc_info.value
        assert hasattr(exception, "retry_after")
        assert exception.retry_after > 0
        assert "10 requests per minute" in exception.message

    def test_rate_limiter_fails_open_on_dynamodb_error(
        self, rate_limiter, mock_dynamodb
    ):
        """Test that rate limiter allows requests when DynamoDB fails."""
        # Mock DynamoDB to raise an error
        from botocore.exceptions import ClientError

        mock_dynamodb.scan.side_effect = ClientError(
            {"Error": {"Code": "ServiceUnavailable", "Message": "Service unavailable"}},
            "Scan",
        )

        # Should allow request despite error
        allowed, retry_after = rate_limiter.check_rate_limit("global")

        assert allowed is True
        assert retry_after is None

    def test_concurrent_requests_under_limit(self, rate_limiter, mock_dynamodb):
        """Test concurrent requests that stay under the rate limit."""
        # Mock scan to return increasing counts as requests are made
        request_counts = [0, 1, 2, 3, 4]
        mock_dynamodb.scan.side_effect = [
            {"Count": count, "Items": []} for count in request_counts
        ]

        def make_request(request_id):
            """Make a single request."""
            try:
                rate_limiter.enforce_rate_limit("global")
                return {"success": True, "request_id": request_id}
            except RateLimitExceeded as e:
                return {"success": False, "error": str(e), "request_id": request_id}

        # Make 5 concurrent requests (under limit of 10)
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_request, i) for i in range(5)]
            results = [future.result() for future in as_completed(futures)]

        # All requests should succeed
        successful = [r for r in results if r["success"]]
        assert len(successful) == 5

    def test_concurrent_requests_exceeding_limit(self, rate_limiter, mock_dynamodb):
        """Test concurrent requests that exceed the rate limit."""
        # Mock scan to return counts that will exceed limit
        # First few requests succeed, then hit limit
        current_time = int(time.time())

        def scan_side_effect(*args, **kwargs):
            """Return increasing counts to simulate concurrent requests."""
            count = getattr(scan_side_effect, "call_count", 0)
            scan_side_effect.call_count = count + 1

            if count < 5:
                # First 5 requests see counts under limit
                return {
                    "Count": count,
                    "Items": [
                        {
                            "request_id": f"global#{current_time}#{i}",
                            "timestamp": current_time,
                        }
                        for i in range(count)
                    ],
                }
            else:
                # Subsequent requests see limit exceeded
                return {
                    "Count": 10,
                    "Items": [
                        {
                            "request_id": f"global#{current_time - 30}#{i}",
                            "timestamp": current_time - 30,
                        }
                        for i in range(10)
                    ],
                }

        mock_dynamodb.scan.side_effect = scan_side_effect

        def make_request(request_id):
            """Make a single request."""
            try:
                rate_limiter.enforce_rate_limit("global")
                return {"success": True, "request_id": request_id}
            except RateLimitExceeded as e:
                return {
                    "success": False,
                    "error": str(e),
                    "request_id": request_id,
                    "retry_after": e.retry_after,
                }

        # Make 12 concurrent requests (exceeds limit of 10)
        with ThreadPoolExecutor(max_workers=12) as executor:
            futures = [executor.submit(make_request, i) for i in range(12)]
            results = [future.result() for future in as_completed(futures)]

        # Some requests should succeed, some should be rate limited
        rate_limited = [r for r in results if not r["success"]]

        # At least some requests should be rate limited
        assert len(rate_limited) > 0

        # Rate limited requests should have retry_after
        for result in rate_limited:
            assert "retry_after" in result
            assert result["retry_after"] > 0

    def test_concurrent_requests_different_identifiers(
        self, rate_limiter, mock_dynamodb
    ):
        """Test concurrent requests with different identifiers don't interfere."""

        # Mock scan to return different counts for different identifiers
        def scan_side_effect(*args, **kwargs):
            """Return counts based on identifier prefix."""
            filter_expr = kwargs.get("ExpressionAttributeValues", {})
            prefix = filter_expr.get(":prefix", "")

            # Each identifier has its own count
            if "user1" in prefix:
                return {"Count": 3, "Items": []}
            elif "user2" in prefix:
                return {"Count": 5, "Items": []}
            else:
                return {"Count": 0, "Items": []}

        mock_dynamodb.scan.side_effect = scan_side_effect

        def make_request(identifier):
            """Make a request with specific identifier."""
            try:
                rate_limiter.enforce_rate_limit(identifier)
                return {"success": True, "identifier": identifier}
            except RateLimitExceeded:
                return {"success": False, "identifier": identifier}

        # Make concurrent requests with different identifiers
        identifiers = ["user1"] * 3 + ["user2"] * 3 + ["user3"] * 3
        with ThreadPoolExecutor(max_workers=9) as executor:
            futures = [executor.submit(make_request, ident) for ident in identifiers]
            results = [future.result() for future in as_completed(futures)]

        # All requests should succeed (each identifier under limit)
        successful = [r for r in results if r["success"]]
        assert len(successful) == 9

    def test_rate_limit_reset_behavior(self, rate_limiter, mock_dynamodb):
        """Test that rate limit resets after time window expires."""
        current_time = int(time.time())

        # First check: at limit
        mock_dynamodb.scan.return_value = {
            "Count": 10,
            "Items": [
                {
                    "request_id": f"global#{current_time - 30}#{i}",
                    "timestamp": current_time - 30,
                }
                for i in range(10)
            ],
        }

        allowed, retry_after = rate_limiter.check_rate_limit("global")
        assert allowed is False
        assert retry_after is not None

        # Second check: after window expires (old requests outside 60s window)
        mock_dynamodb.scan.return_value = {"Count": 0, "Items": []}

        allowed, retry_after = rate_limiter.check_rate_limit("global")
        assert allowed is True
        assert retry_after is None

    def test_thread_safety_of_request_recording(self, rate_limiter, mock_dynamodb):
        """Test that request recording is thread-safe."""
        recorded_requests = []
        lock = threading.Lock()

        def record_side_effect(*args, **kwargs):
            """Track recorded requests in thread-safe manner."""
            with lock:
                item = kwargs.get("Item", {})
                recorded_requests.append(item)

        mock_dynamodb.put_item.side_effect = record_side_effect

        # Record multiple requests concurrently
        def record_request(request_id):
            rate_limiter.record_request(f"user{request_id}")
            return request_id

        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(record_request, i) for i in range(10)]
            [future.result() for future in as_completed(futures)]

        # All requests should be recorded
        assert len(recorded_requests) == 10

        # Each request should have unique identifier
        identifiers = [r["identifier"] for r in recorded_requests]
        assert len(set(identifiers)) == 10
