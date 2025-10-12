"""
Comprehensive unit tests for data models and validation.
Tests Pydantic model validation, data transformation functions, and team statistics calculations.
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from src.models import GameDataRecord
from src.data_utils import validate_games_data, get_sample_games_data


class TestGameDataRecord:
    """Test cases for Pydantic GameDataRecord model validation."""

    def test_valid_game_data_record(self):
        """Test GameDataRecord with valid data."""
        games = [
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]

        record = GameDataRecord(games_data=games)

        assert record.pk == "GAMES"
        assert len(record.games_data) == 1
        assert record.games_data[0]["home_team"] == "FC Premier (CA) B2014 HB - Black"
        assert record.ingestion_date  # Should have a timestamp

        # Verify timestamp is in PDT timezone
        parsed_time = datetime.fromisoformat(record.ingestion_date)
        assert parsed_time.tzinfo is not None

    def test_empty_games_data(self):
        """Test GameDataRecord with empty games list."""
        record = GameDataRecord(games_data=[])

        assert record.pk == "GAMES"
        assert len(record.games_data) == 0
        assert record.ingestion_date

    def test_multiple_games_data(self):
        """Test GameDataRecord with multiple games."""
        games = get_sample_games_data()

        record = GameDataRecord(games_data=games)

        assert record.pk == "GAMES"
        assert len(record.games_data) == 3
        assert record.games_data[0]["home_team"] == games[0]["home_team"]
        assert record.games_data[1]["home_team"] == games[1]["home_team"]
        assert record.games_data[2]["home_team"] == games[2]["home_team"]

    def test_invalid_games_data_type(self):
        """Test GameDataRecord with invalid games_data type."""
        with pytest.raises(ValidationError):
            GameDataRecord(games_data="not a list")

        with pytest.raises(ValidationError):
            GameDataRecord(games_data=None)

    def test_custom_pk_and_timestamp(self):
        """Test GameDataRecord with custom pk and timestamp."""
        custom_timestamp = "2025-01-01T12:00:00-08:00"
        games = get_sample_games_data()

        record = GameDataRecord(
            pk="CUSTOM_GAMES", ingestion_date=custom_timestamp, games_data=games
        )

        assert record.pk == "CUSTOM_GAMES"
        assert record.ingestion_date == custom_timestamp
        assert len(record.games_data) == 3

    def test_dynamodb_conversion(self):
        """Test conversion to DynamoDB format."""
        games = get_sample_games_data()
        record = GameDataRecord(games_data=games)

        # Convert to DynamoDB item
        item = record.to_dynamodb_item()

        assert item["pk"] == "GAMES"
        assert "ingestion_date" in item
        assert "games_data" in item
        assert len(item["games_data"]) == 3
        assert item["games_data"][0]["home_team"] == "FC Premier (CA) B2014 HB - Black"

        # Verify all required fields are present in DynamoDB item
        required_fields = ["pk", "ingestion_date", "games_data"]
        for field in required_fields:
            assert field in item


class TestDataValidation:
    """Test cases for data validation functions."""

    def test_validate_valid_games_data(self):
        """Test validation with valid games data."""
        valid_games = get_sample_games_data()
        assert validate_games_data(valid_games) is True

    def test_validate_empty_games_data(self):
        """Test validation with empty games data."""
        assert validate_games_data([]) is False
        assert validate_games_data(None) is False

    def test_validate_missing_required_fields(self):
        """Test validation with missing required fields."""
        # Missing date
        invalid_games = [
            {
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]
        assert validate_games_data(invalid_games) is False

        # Missing time
        invalid_games = [
            {
                "date": "Saturday, September 06, 2025",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]
        assert validate_games_data(invalid_games) is False

        # Missing home_team
        invalid_games = [
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]
        assert validate_games_data(invalid_games) is False

        # Missing away_team
        invalid_games = [
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]
        assert validate_games_data(invalid_games) is False

        # Missing result
        invalid_games = [
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]
        assert validate_games_data(invalid_games) is False

        # Missing location
        invalid_games = [
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
            }
        ]
        assert validate_games_data(invalid_games) is False

    def test_validate_empty_team_names(self):
        """Test validation with empty team names."""
        # Empty home team
        invalid_games = [
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]
        assert validate_games_data(invalid_games) is False

        # Empty away team
        invalid_games = [
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]
        assert validate_games_data(invalid_games) is False

        # Whitespace-only team names
        invalid_games = [
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "   ",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            }
        ]
        assert validate_games_data(invalid_games) is False

    def test_validate_empty_result_allowed(self):
        """Test validation allows empty result for unplayed games."""
        valid_games = [
            {
                "date": "Sunday, October 05, 2025",
                "time": "12:25PM PDT",
                "home_team": "Culture FC B14 Blue",
                "away_team": "Laguna Beach Football Club LBFC B14 Black",
                "result": "",  # Empty result is valid for unplayed games
                "location": "La Quinta High School - JV",
            }
        ]
        assert validate_games_data(valid_games) is True

    def test_validate_mixed_valid_invalid_games(self):
        """Test validation with mix of valid and invalid games."""
        mixed_games = [
            # Valid game
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger",
            },
            # Invalid game - missing date
            {
                "time": "12:25PM PDT",
                "home_team": "Culture FC B14 Blue",
                "away_team": "Laguna Beach Football Club LBFC B14 Black",
                "result": "",
                "location": "La Quinta High School - JV",
            },
        ]
        assert validate_games_data(mixed_games) is False
