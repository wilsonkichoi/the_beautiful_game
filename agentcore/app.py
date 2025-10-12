"""
AgentCore Runtime Application for Soccer Analytics Agent

This module implements the AgentCore Runtime using the official AWS Bedrock AgentCore SDK.
It wraps the SoccerAnalyticsAgent with Strands framework for deployment to AgentCore Runtime.

Requirements:
- 1.5: AgentCore Runtime with Python 3.12+
- 1.6: Authentication validation (handled by AgentCore Runtime)
- Uses bedrock_agentcore.runtime.BedrockAgentCoreApp

Based on: https://github.com/aws/bedrock-agentcore-sdk-python
"""

import logging
import os
import sys
from typing import Dict, Any

# Add src to path for imports
# In Docker: /app/src/ (src is copied to same directory as app.py)
# Locally: ../src/ (src is in parent directory)
app_dir = os.path.dirname(__file__)
src_path_docker = os.path.join(app_dir, "src")
src_path_local = os.path.join(app_dir, "..", "src")

# Try Docker path first, then local path
if os.path.exists(src_path_docker):
    sys.path.insert(0, src_path_docker)
elif os.path.exists(src_path_local):
    sys.path.insert(0, os.path.abspath(src_path_local))
else:
    # Fallback: try both anyway
    sys.path.insert(0, src_path_docker)
    sys.path.insert(0, os.path.abspath(src_path_local))

from bedrock_agentcore import BedrockAgentCoreApp  # noqa: E402
from soccer_agent import SoccerAnalyticsAgent  # noqa: E402
from config import Config  # noqa: E402

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Initialize BedrockAgentCoreApp
app = BedrockAgentCoreApp()

# Load table names from runtime config if available
def load_table_names_from_config():
    """Load table names from runtime config file."""
    import json
    
    config_path = os.path.join(app_dir, "runtime_config.json")
    if os.path.exists(config_path):
        try:
            with open(config_path, "r") as f:
                runtime_config = json.load(f)
            
            if "rate_limits_table_name" in runtime_config:
                os.environ["RATE_LIMITS_TABLE_NAME"] = runtime_config["rate_limits_table_name"]
                logger.info(f"Loaded rate limits table: {runtime_config['rate_limits_table_name']}")
            
            if "games_table_name" in runtime_config:
                os.environ["GAMES_TABLE_NAME"] = runtime_config["games_table_name"]
                logger.info(f"Loaded games table: {runtime_config['games_table_name']}")
        except Exception as e:
            logger.warning(f"Could not load runtime config: {e}")

# Load table names before initializing config
load_table_names_from_config()

# Initialize configuration
config = Config()

# Global agent instance (lazy initialization)
agent_instance = None


def get_agent() -> SoccerAnalyticsAgent:
    """
    Get or create the global agent instance.

    Returns:
        Initialized SoccerAnalyticsAgent
    """
    global agent_instance
    if agent_instance is None:
        logger.info("Initializing SoccerAnalyticsAgent...")
        agent_instance = SoccerAnalyticsAgent(config=config)
        logger.info(
            f"Agent initialized successfully with {agent_instance.llm_provider} LLM"
        )
    return agent_instance


@app.entrypoint
def soccer_analytics_agent(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    AgentCore Runtime entrypoint for soccer analytics queries.

    This function is invoked by the AgentCore Runtime when a request is received.
    Authentication and authorization are handled by the AgentCore Runtime platform.

    Args:
        payload: Request payload containing:
            - prompt: User query about soccer analytics
            - games_data: Optional game data (fetches latest if not provided)
            - user_id: Optional user identifier for per-user rate limiting

    Returns:
        Dictionary with analysis results:
        {
            "query": str,
            "result": str,
            "timestamp": str,
            "llm_provider": str,
            "data_version": str,
            "rate_limit_remaining": int
        }

    Raises:
        ValueError: If payload is invalid or query fails
    """
    try:
        # RATE LIMITING - Check before processing
        from rate_limiter import RateLimiter, RateLimitExceeded

        rate_limiter = RateLimiter(config)

        # Use global rate limiting by default, or per-user if user_id provided
        identifier = payload.get("user_id", "global")

        try:
            rate_limiter.enforce_rate_limit(identifier)
            logger.info(f"Rate limit check passed for {identifier}")
        except RateLimitExceeded as e:
            logger.warning(f"Rate limit exceeded for {identifier}: {e.message}")
            # Convert Decimal to int for JSON serialization
            retry_after = int(e.retry_after) if hasattr(e.retry_after, '__int__') else e.retry_after
            return {
                "error": "rate_limit_exceeded",
                "message": e.message,
                "retry_after": retry_after,
                "remaining": 0,
                "limit": config.rate_limit,
            }

        # Extract user query from payload
        user_query = payload.get("prompt")
        if not user_query:
            raise ValueError("Missing 'prompt' field in request payload")

        # Optional: Get games data from payload
        games_data = payload.get("games_data")

        logger.info(f"Processing query: {user_query}")

        # Get agent instance and process query
        agent = get_agent()
        result = agent.analyze_query(user_query, games_data)

        # Add rate limit information to response
        remaining = rate_limiter.get_remaining_requests(identifier)
        # Convert Decimal to int for JSON serialization
        result["rate_limit_remaining"] = int(remaining) if hasattr(remaining, '__int__') else remaining
        result["rate_limit_total"] = config.rate_limit

        logger.info(
            f"Query processed successfully (remaining: {remaining}/{config.rate_limit})"
        )

        return result

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        return {"error": "Validation error", "message": str(e)}
    except Exception as e:
        logger.error(f"Internal error: {e}", exc_info=True)
        return {
            "error": "Internal server error",
            "message": "An unexpected error occurred processing your query",
        }


if __name__ == "__main__":
    logger.info("Starting Soccer Analytics AgentCore Runtime")
    logger.info(f"AWS Region: {config.aws_region}")
    logger.info(f"Default LLM Provider: {config.DEFAULT_LLM_PROVIDER}")

    # Run the AgentCore Runtime application
    # This starts the HTTP server and handles all runtime concerns
    app.run()
