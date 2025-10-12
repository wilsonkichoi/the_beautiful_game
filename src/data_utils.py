"""
Simple data utilities for soccer analytics POC.
Just store and retrieve complete games JSON - let the AI do the analysis.

DynamoDB Table Structure:
- Partition Key: PK (String) - always "GAMES"
- Sort Key: created_on (String) - ISO timestamp when stored
- games_data: JSON blob with complete list of games
"""

import boto3
import os
from datetime import datetime
from typing import List, Optional
from botocore.exceptions import ClientError
import pytz

try:
    from .config import Config
except ImportError:
    from config import Config


class DataManager:
    """Simple data manager - just store and retrieve games JSON."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()

        # Use AWS profile if set (for AWS SSO)
        aws_profile = os.getenv("AWS_PROFILE")
        if aws_profile:
            session = boto3.Session(profile_name=aws_profile)
            self.dynamodb = session.resource(
                "dynamodb", region_name=self.config.aws_region
            )
        else:
            self.dynamodb = boto3.resource(
                "dynamodb", region_name=self.config.aws_region
            )

        self.table = self.dynamodb.Table(self.config.games_table_name)
        self.pdt_tz = pytz.timezone("US/Pacific")

    def store_games_data(self, games: List[dict]) -> str:
        """Store games list with timestamp - super simple."""

        # Basic validation - just check it's not empty
        if not games:
            raise ValueError("Games data cannot be empty")

        # Generate timestamp
        created_on = datetime.now(self.pdt_tz).isoformat()

        # Store in DynamoDB - simple schema
        item = {
            "PK": "GAMES",
            "created_on": created_on,
            "games_data": games,
        }
        self.table.put_item(Item=item)
        return created_on

    def get_latest_games_data(self) -> Optional[List[dict]]:
        """Get the most recent games data - just the games list."""
        try:
            # Query all records for PK="GAMES" and sort by created_on descending
            response = self.table.query(
                KeyConditionExpression="PK = :pk",
                ExpressionAttributeValues={":pk": "GAMES"},
                ScanIndexForward=False,  # Sort descending (latest first)
                Limit=1,
            )

            if not response.get("Items"):
                return None

            # Return just the games data - let AI do the analysis
            return response["Items"][0]["games_data"]

        except ClientError as e:
            print(f"Error getting latest games data: {e}")
            return None


def validate_games_data(games: List[dict]) -> bool:
    """
    Simple validation - just check basic structure.
    Let the AI agent handle the detailed analysis.
    """
    if not games:
        return False

    required_fields = ["date", "time", "home_team", "away_team", "result", "location"]

    for game in games:
        # Check all required fields exist
        for field in required_fields:
            if field not in game:
                return False

        # Basic check - team names not empty
        if not game["home_team"].strip() or not game["away_team"].strip():
            return False

    return True


def get_sample_games_data() -> List[dict]:
    """Return sample games data for testing."""
    return [
        {
            "date": "Saturday, September 06, 2025",
            "time": "10:50AM PDT",
            "home_team": "FC Premier (CA) B2014 HB - Black",
            "away_team": "Strikers FC Irvine 2014 Faye",
            "result": "4-4",
            "location": "Marina High School - Field SS1 9v9 Edinger",
        },
        {
            "date": "Sunday, October 05, 2025",
            "time": "12:25PM PDT",
            "home_team": "Culture FC B14 Blue",
            "away_team": "Laguna Beach Football Club LBFC B14 Black",
            "result": "",
            "location": "La Quinta High School - JV",
        },
        {
            "date": "Saturday, October 11, 2025",
            "time": "2:00PM PDT",
            "home_team": "Laguna Beach Football Club LBFC B14 Black",
            "away_team": "FC Premier (CA) B2014 HB - Black",
            "result": "2-1",
            "location": "Laguna Beach High School - Main Field",
        },
    ]
