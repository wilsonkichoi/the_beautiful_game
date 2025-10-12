"""
Super simple data models for soccer analytics POC.
Just store timestamp + games JSON.
"""

from datetime import datetime
import pytz
from typing import List
from pydantic import BaseModel, Field


class GameDataRecord(BaseModel):
    """Simple record: timestamp + games JSON - FOR POC SIMPLICITY."""

    pk: str = Field(default="GAMES", description="Fixed partition key")
    ingestion_date: str = Field(
        default_factory=lambda: datetime.now(pytz.timezone("US/Pacific")).isoformat()
    )
    games_data: List[dict] = Field(..., description="Raw games list as JSON")

    def to_dynamodb_item(self) -> dict:
        """Convert to DynamoDB item - just timestamp + JSON."""
        return {
            "pk": self.pk,
            "ingestion_date": self.ingestion_date,
            "games_data": self.games_data,
        }
