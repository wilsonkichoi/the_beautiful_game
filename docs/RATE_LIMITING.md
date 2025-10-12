# Rate Limiting System

## Overview

The soccer analytics AI agent implements a global rate limiting system to control API usage and manage costs. The system limits queries to **10 requests per minute** across all users.

## Architecture

### Components

1. **RateLimiter Class** (`src/rate_limiter.py`)
   - Implements sliding window rate limiting
   - Uses DynamoDB for distributed rate limit tracking
   - Automatic cleanup via DynamoDB TTL

2. **DynamoDB Table** (`RateLimits`)
   - Stores request records with timestamps
   - TTL automatically removes old records after 2 minutes
   - Supports both global and per-user rate limiting

3. **Exception Handling** (`RateLimitExceeded`)
   - User-friendly error messages
   - Includes retry-after information
   - Graceful degradation on errors

## Features

### Global Rate Limiting
- **Limit**: 10 requests per minute
- **Scope**: Global across all users
- **Window**: 60-second sliding window
- **Cleanup**: Automatic via DynamoDB TTL (2 minutes)

### User-Friendly Error Messages
When rate limit is exceeded, users receive:
```
Rate limit exceeded. You have made too many requests.
Please wait 30 seconds before trying again.
(Limit: 10 requests per minute)
```

### Automatic Cleanup
- DynamoDB TTL automatically removes records older than 2 minutes
- No manual cleanup required
- Efficient storage usage

### Fail-Open Design
- If DynamoDB is unavailable, requests are allowed
- Prevents service disruption due to rate limiting infrastructure issues
- Logs errors for monitoring

## Usage

### Basic Usage

```python
from src.rate_limiter import RateLimiter, RateLimitExceeded

# Initialize rate limiter
rate_limiter = RateLimiter()

# Check and enforce rate limit
try:
    rate_limiter.enforce_rate_limit("global")
    # Process request
    print("Request allowed")
except RateLimitExceeded as e:
    print(f"Rate limited: {e.message}")
    print(f"Retry after: {e.retry_after} seconds")
```

### Check Rate Limit Without Enforcing

```python
# Check if request would be allowed
allowed, retry_after = rate_limiter.check_rate_limit("global")

if allowed:
    # Process request
    rate_limiter.record_request("global")
else:
    print(f"Rate limited. Retry after {retry_after} seconds")
```

### Get Remaining Requests

```python
# Get number of remaining requests in current window
remaining = rate_limiter.get_remaining_requests("global")
print(f"Remaining requests: {remaining}")
```

### Per-User Rate Limiting

```python
# Use custom identifier for per-user limits
user_id = "user123"

try:
    rate_limiter.enforce_rate_limit(user_id)
    # Process request
except RateLimitExceeded as e:
    print(f"User {user_id} rate limited")
```

### Reset Rate Limit (Admin/Testing)

```python
# Reset rate limit for an identifier
rate_limiter.reset_rate_limit("global")
```

## Configuration

Rate limiting is configured in `src/config.py`:

```python
class Config:
    # Rate limiting - 10 queries per minute globally
    GLOBAL_RATE_LIMIT: int = 10  # queries per minute
    
    @property
    def rate_limit(self) -> int:
        return int(os.getenv("RATE_LIMIT_PER_MINUTE", self.GLOBAL_RATE_LIMIT))
```

### Environment Variables

- `RATE_LIMIT_PER_MINUTE`: Override default rate limit (default: 10)

## DynamoDB Table Schema

### Table: RateLimits

**Primary Key:**
- `request_id` (String, HASH): Unique identifier for each request

**Attributes:**
- `request_id`: Format: `{identifier}#{timestamp}#{unique_id}`
- `timestamp`: Unix timestamp when request was made
- `ttl`: Unix timestamp for automatic deletion (timestamp + 120 seconds)
- `identifier`: Rate limit identifier (e.g., "global", "user123")

**TTL Configuration:**
- Enabled on `ttl` attribute
- Records automatically deleted 2 minutes after creation

## Testing

### Unit Tests

Run unit tests with mocked DynamoDB:

```bash
uv run pytest tests/test_rate_limiter.py -v
```

### Integration Tests

Test with real DynamoDB (requires AWS credentials):

```bash
# Login to AWS SSO
aws sso login --profile <your-profile-name>

# Run integration test
uv run python scripts/test_rate_limits.py
```

### Test Scenarios

The test script demonstrates:
1. **Under Limit**: First 10 requests succeed
2. **Over Limit**: Requests 11-15 are blocked with retry information
3. **Window Expiry**: After 60 seconds, new requests are allowed
4. **Multiple Identifiers**: Different identifiers have separate limits

## Integration with AgentCore

### In Agent Handler

```python
from src.rate_limiter import RateLimiter, RateLimitExceeded

def handle_query(query: str, user_id: str = "global"):
    """Handle user query with rate limiting."""
    rate_limiter = RateLimiter()
    
    try:
        # Enforce rate limit
        rate_limiter.enforce_rate_limit(user_id)
        
        # Process query
        result = process_query(query)
        
        # Include remaining requests in response
        remaining = rate_limiter.get_remaining_requests(user_id)
        result["rate_limit_remaining"] = remaining
        
        return result
        
    except RateLimitExceeded as e:
        return {
            "error": "rate_limit_exceeded",
            "message": e.message,
            "retry_after": e.retry_after
        }
```

### In Streamlit UI

```python
import streamlit as st
from src.rate_limiter import RateLimiter, RateLimitExceeded

# Show rate limit status
rate_limiter = RateLimiter()
remaining = rate_limiter.get_remaining_requests("global")

st.sidebar.metric(
    "Remaining Queries",
    f"{remaining}/10",
    help="Queries remaining in current minute"
)

# Handle rate limit errors
try:
    response = query_agent(user_input)
except RateLimitExceeded as e:
    st.error(e.message)
    st.info(f"Please wait {e.retry_after} seconds before trying again")
```

## Monitoring

### CloudWatch Metrics

Monitor rate limiting through:
- DynamoDB table metrics (read/write capacity)
- Lambda function errors (rate limit exceptions)
- Custom metrics for rate limit hits

### Logging

Rate limiter logs:
- DynamoDB errors (fail-open scenarios)
- Rate limit violations
- Request recording failures

## Cost Considerations

### DynamoDB Costs

- **On-Demand Pricing**: Pay per request
- **Typical Usage**: ~10-15 requests per query check
- **TTL**: No additional cost for automatic cleanup
- **Estimated Cost**: <$1/month for moderate usage

### Optimization

- Use global identifier for cost-effective global limiting
- Per-user limiting increases DynamoDB operations
- Consider caching for high-traffic scenarios

## Troubleshooting

### Rate Limit Not Working

1. **Check DynamoDB Table**: Verify `RateLimits` table exists
2. **Check TTL**: Ensure TTL is enabled on `ttl` attribute
3. **Check Permissions**: Verify IAM permissions for DynamoDB access
4. **Check Logs**: Review CloudWatch logs for errors

### False Positives

If legitimate requests are blocked:
1. Check system clock synchronization
2. Verify rate limit configuration
3. Review DynamoDB scan results
4. Consider increasing rate limit

### DynamoDB Errors

Rate limiter fails open on DynamoDB errors:
- Requests are allowed when DynamoDB is unavailable
- Errors are logged for monitoring
- Service continues to function

## Security Considerations

### Distributed Denial of Service (DDoS)

- Global rate limiting provides basic DDoS protection
- Consider AWS WAF for additional protection
- Monitor for unusual traffic patterns

### Rate Limit Bypass

- Rate limits are enforced server-side
- Cannot be bypassed by client manipulation
- DynamoDB provides consistent enforcement

### Data Privacy

- Request records contain only timestamps and identifiers
- No sensitive user data stored
- Automatic cleanup via TTL

## Future Enhancements

### Potential Improvements

1. **Tiered Rate Limiting**: Different limits for different user tiers
2. **Burst Allowance**: Allow short bursts above the limit
3. **Adaptive Limits**: Adjust limits based on system load
4. **Rate Limit Headers**: Include rate limit info in HTTP headers
5. **Redis Backend**: Use Redis for lower latency (optional)

### Monitoring Enhancements

1. **Custom CloudWatch Metrics**: Track rate limit hits
2. **Alerting**: Alert on high rate limit violation rates
3. **Dashboard**: Visualize rate limiting metrics
4. **Analytics**: Analyze usage patterns

## References

- **Requirements**: 8.9, 8.10
- **Design Document**: `.kiro/specs/soccer-analytics-ai-agent/design.md`
- **Implementation**: `src/rate_limiter.py`
- **Tests**: `tests/test_rate_limiter.py`
