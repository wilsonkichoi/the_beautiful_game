"""
Soccer Analytics Agent using Strands framework.
Uses AWS Bedrock Claude Sonnet 4.5 exclusively.

Requirements:
- 1.1: Use Strands Agent with Bedrock Claude Sonnet 4.5
- 1.4: Respond with relevant soccer analytics within 10 seconds
- 2.1: Analyze team statistics, historical performance, and match predictions
- 2.2: Provide structured analytics with win/draw/loss probabilities
"""

import json
import datetime
import os
from typing import Dict, List, Optional

try:
    from .config import Config
    from .data_utils import DataManager
except ImportError:
    from config import Config
    from data_utils import DataManager

# Strands imports - will be installed via pip
try:
    from strands import Agent
    from strands.models import BedrockModel
except ImportError:
    print("Warning: Strands not installed. Install with: pip install strands-agents")
    Agent = None
    BedrockModel = None


class SoccerAnalyticsAgent:
    """
    Soccer analytics agent using Strands framework.

    Uses AWS Bedrock Claude Sonnet 4.5 exclusively.
    """

    def __init__(
        self, config: Optional[Config] = None, llm_provider: Optional[str] = None
    ):
        """
        Initialize the soccer analytics agent.

        Args:
            config: Configuration object (uses default if None)
            llm_provider: Override default LLM provider (only "claude" supported)
        """
        self.config = config or Config()
        self.llm_provider = llm_provider or self.config.DEFAULT_LLM_PROVIDER
        self.data_manager = DataManager(self.config)

        # Initialize Strands agent with configured LLM
        self.agent = self._initialize_agent()

    def _initialize_agent(self) -> Optional[Agent]:
        """
        Initialize Strands agent with Bedrock Claude Sonnet 4.5.

        Returns:
            Configured Strands Agent or None if initialization fails
        """
        if Agent is None or BedrockModel is None:
            print("Error: Strands framework not available")
            return None

        try:
            # Try primary LLM provider
            model = self._get_model_instance(self.llm_provider)

            # Create Strands agent with system prompt
            agent = Agent(
                model=model, system_prompt=self.config.SOCCER_ANALYST_SYSTEM_PROMPT
            )

            print(f"✓ Initialized agent with {self.llm_provider} LLM")
            return agent

        except Exception as e:
            print(f"Failed to initialize agent: {e}")
            return None 

    def _get_model_instance(self, provider: str):
        """
        Get Bedrock Claude Sonnet 4.5 model instance.

        Args:
            provider: LLM provider name (only "claude" supported)

        Returns:
            Configured BedrockModel instance

        Raises:
            ValueError: If provider is not "claude"
            Exception: If model initialization fails
        """
        if provider == "claude":
            return BedrockModel(
                model_id=self.config.CLAUDE_MODEL,
                temperature=self.config.LLM_TEMPERATURE,
                max_tokens=self.config.LLM_MAX_TOKENS,
                region_name=self.config.aws_region,
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}. Only 'claude' (Bedrock Claude Sonnet 4.5) is supported.")

    def analyze_query(
        self, user_query: str, games_data: Optional[List[dict]] = None
    ) -> Dict:
        """
        Analyze user query and provide soccer analytics.

        Args:
            user_query: User's question about soccer analytics
            games_data: Optional game data (fetches latest if None)

        Returns:
            Dictionary with analysis results:
            {
                "query": str,
                "result": str,
                "timestamp": str,
                "llm_provider": str,
                "data_version": str
            }

        Raises:
            ValueError: If agent not initialized or query fails
        """
        if self.agent is None:
            raise ValueError("Agent not initialized - check LLM configuration")

        # Get latest games data if not provided
        if games_data is None:
            games_data = self.data_manager.get_latest_games_data()
            if not games_data:
                raise ValueError("No game data available - upload a PDF schedule first")

        # Format input for agent
        current_time = datetime.datetime.now().isoformat()
        formatted_input = f"""
Current Time: {current_time}
Game Data: {json.dumps(games_data, indent=2)}
User Query: "{user_query}"
"""

        try:
            # Execute agent analysis
            result = self.agent(formatted_input)

            # Convert result to string if it's an AgentResult object
            if hasattr(result, "message") and isinstance(result.message, dict):
                # Strands AgentResult object with message dict
                content = result.message.get("content", [])
                if content and isinstance(content, list) and len(content) > 0:
                    result_text = content[0].get("text", str(result))
                else:
                    result_text = str(result)
            else:
                # Simple string or other type
                result_text = str(result)

            # Parse and structure response
            return {
                "query": user_query,
                "result": result_text,
                "timestamp": current_time,
                "llm_provider": self.llm_provider,
            }

        except Exception as e:
            raise ValueError(f"Agent analysis failed: {e}") from e

    def _parse_response(self, raw_response: str) -> Dict:
        """
        Parse agent response into structured format.

        Args:
            raw_response: Raw text response from agent

        Returns:
            Structured response dictionary
        """
        # For now, return raw response
        # Can add parsing logic later if needed
        return {"analysis": raw_response, "format": "text"}


# Convenience function for quick testing
def create_agent(llm_provider: Optional[str] = None) -> SoccerAnalyticsAgent:
    """
    Create a soccer analytics agent with optional LLM provider override.

    Args:
        llm_provider: Override default LLM provider

    Returns:
        Configured SoccerAnalyticsAgent instance
    """
    return SoccerAnalyticsAgent(llm_provider=llm_provider)
