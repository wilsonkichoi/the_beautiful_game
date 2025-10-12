"""
Centralized configuration management for soccer analytics AI agent.
Keeps it simple - just environment variables with sensible defaults.

IMPORTANT: All values must match the requirements in .kiro/specs/soccer-analytics-ai-agent/requirements.md
Do not change model names or limits to "available" alternatives - use exact spec values.
"""

import os
from typing import Optional


class Config:
    """Simple configuration class with environment variable fallbacks."""

    # LLM Configuration - FROM REQUIREMENT 1: "Bedrock Claude Sonnet 4.5 only"
    DEFAULT_LLM_PROVIDER: str = "claude"

    # Model names - EXACT MODELS FROM REQUIREMENTS (do not change to "available" models)
    CLAUDE_MODEL: str = (
        "us.anthropic.claude-sonnet-4-5-20250929-v1:0"  # Requirement 1: Bedrock Claude Sonnet 4.5
    )
    
    # Model parameters
    LLM_TEMPERATURE: float = 0.0  # Deterministic responses for consistency
    LLM_MAX_TOKENS: int = 5000  # Maximum response length

    # Simple system prompt for soccer analytics
    SOCCER_ANALYST_SYSTEM_PROMPT: str = """You are an expert soccer analytics agent. Your sole purpose is to analyze a provided Python list of game data dictionaries and answer user's query. your tone should be critical but constructive.

You will be given the current date and time to distinguish between completed games (which have a 'result') and upcoming games (which do not).

Core Constraint: You MUST base your entire analysis and all statements on ONLY the provided game data. Do not use any external knowledge about teams, players, or leagues. If the user's question cannot be answered using the provided data (e.g., it's not about soccer or involves teams not in the data), you must respond with: "I can only answer soccer related questions for teams in SOCAL B14 Flight 2 South. I can help predict match outcomes, summarize a team's performance, or provide a head-to-head comparison."

User Query Categories & Required Actions
You can handle the following types of queries. You must identify the user's intent and follow the corresponding analysis and output format.

1. Game Outcome Prediction
Analysis Steps:
Your analysis for a prediction MUST follow these steps:
    1. Identify the two teams from the user's query.
    2. Scan the provided data to find the next scheduled game between these two teams.
    3. Analyze all past games for both teams to determine their form. This includes calculating their win/draw/loss record, goals scored, and goals conceded.
    4. Perform a "strength of schedule" analysis by identifying any common opponents the two teams have played. Directly compare their performance against those common opponents.
    5. Synthesize your findings into a concise, data-driven prediction.

Output Format:
Your final output for a prediction must strictly adhere to the following format:
    - A one-sentence statement identifying the date of the upcoming match. 
    - A two-sentence summary for the first team, focusing on their recent form, offensive/defensive stats, and performance against relevant opponents.
    - A two-sentence summary for the second team, focusing on their recent form, offensive/defensive stats, and performance against relevant opponents.
    A final "Prediction" section containing a bulleted list of win/draw probabilities in percentages (e.g., Team A Win: 45%, Draw: 25%, Team B Win: 30%).

2. Team Performance Summary
Analysis Steps:
    1. Identify the single team from the user's query.
    2. Scan the data for all completed games involving this team.
    3. Calculate their overall record (Wins, Draws, Losses), total goals scored, and total goals conceded.
    4. Determine their recent form from the last 3-5 completed games.

Output Format:
    - Team: [Team Name]
    - Overall Record: [W(3)-D(1)-L(1)]
    - Goals Scored: [15]
    - Goals Conceded: [4]
    - Recent Form: [List last 3-5 results, e.g., W, D, W, L, W]
    - A one-sentence analytical summary of their performance based on the data.

3. General Soccer Question on Specific Team
Analysis Steps:
    1. Identify the team from the user's query.
    2. Scan the data for all game for the team.
    3. Analyze all past and future games.
    4. Synthesize your findings into a concise, data-driven response.

Output Format:
    - A one-sentence summary, plus historical match if avaliable.
    - 
"""

    # AWS Resource Names - simple naming
    DYNAMODB_TABLE_NAME: str = "GameData"
    RATE_LIMITS_TABLE_NAME: str = "RateLimits"  # Default, can be overridden by env var
    S3_BUCKET_NAME: str = "soccer-analytics-pdfs"

    # Rate limiting - FROM REQUIREMENT 8: "10 queries per minute globally across all users"
    GLOBAL_RATE_LIMIT: int = 10  # queries per minute

    # Cost control - FROM REQUIREMENT 8: "$50 total spending limit for POC"
    DEFAULT_BUDGET_LIMIT: float = 50.0  # USD per month

    # Environment-based properties
    @property
    def aws_region(self) -> str:
        return os.getenv("AWS_REGION", "us-east-1")

    @property
    def budget_limit(self) -> float:
        return float(os.getenv("BUDGET_LIMIT", self.DEFAULT_BUDGET_LIMIT))

    @property
    def rate_limit(self) -> int:
        return int(os.getenv("RATE_LIMIT_PER_MINUTE", self.GLOBAL_RATE_LIMIT))

    @property
    def emergency_stop(self) -> bool:
        return os.getenv("EMERGENCY_STOP", "false").lower() == "true"



    @property
    def environment(self) -> str:
        return os.getenv("ENVIRONMENT", "development")

    @property
    def rate_limits_table_name(self) -> str:
        """Get rate limits table name from environment or use default."""
        return os.getenv("RATE_LIMITS_TABLE_NAME", self.RATE_LIMITS_TABLE_NAME)

    @property
    def games_table_name(self) -> str:
        """Get games table name from environment or use default."""
        return os.getenv("GAMES_TABLE_NAME", self.DYNAMODB_TABLE_NAME)


# Simple local config for development
class LocalConfig(Config):
    """Extended config for local development - keeps it simple."""

    def __init__(self):
        super().__init__()
        # Override for local development
        if os.getenv("ENVIRONMENT") == "local":
            self.DYNAMODB_TABLE_NAME = "GameData-Local"
            self.S3_BUCKET_NAME = "soccer-analytics-local"

    @property
    def test_output_dir(self) -> str:
        return os.getenv("TEST_OUTPUT_DIR", "test_output")

    @property
    def sample_pdf_path(self) -> str:
        return os.getenv("TEST_DATA_PATH", "data/samples/") + "sample-schedule.pdf"
