#!/usr/bin/env python3
"""
Test interface for soccer analytics AI agent.
Contains mock implementations for testing without external dependencies.
"""
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import LocalConfig


class MockTestInterface:
    """Mock test interface for unit testing without external dependencies."""

    def __init__(self):
        self.config = LocalConfig()

    def extract_game_info_mock(self, pdf_path: str) -> list:
        """Mock PDF extraction for testing without LLM."""
        # Mock game data structure matching requirements
        mock_games = [
            {
                "date": "Saturday, September 06, 2025",
                "id": "9158",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            },
            {
                "date": "Sunday, October 05, 2025",
                "id": "9187",
                "time": "12:25PM PDT",
                "home_team": "Culture FC B14 Blue",
                "away_team": "Laguna Beach Football Club LBFC B14 Black",
                "result": "",
                "location": "La Quinta High School - JV",
            },
        ]

        return mock_games

    def query_agent_mock(self, query: str) -> dict:
        """Mock agent query for testing without LLM."""
        mock_response = {
            "match_date": "The next Culture FC vs LBFC game is scheduled for Sunday, October 05, 2025.",
            "team1_analysis": "Culture FC B14 Blue has shown strong offensive capabilities this season. They have maintained a solid defensive record against similar opponents.",
            "team2_analysis": "Laguna Beach Football Club LBFC B14 Black has demonstrated consistent performance. Their recent form shows balanced play in both attack and defense.",
            "prediction": {"Culture FC win": "45%", "Draw": "30%", "LBFC win": "25%"},
        }

        return mock_response

    def save_test_data(self, games_data: list) -> Path:
        """Save test data to output directory."""
        output_dir = Path(self.config.test_output_dir)
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / "extracted_games.json"
        with open(output_file, "w") as f:
            json.dump(games_data, f, indent=2)

        return output_file
