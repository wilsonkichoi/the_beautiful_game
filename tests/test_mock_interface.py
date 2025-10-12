"""
Unit tests for mock test interface.
"""

import json
from pathlib import Path
from tests.test_interface import MockTestInterface


def test_mock_pdf_extraction():
    """Test mock PDF extraction returns expected structure."""
    interface = MockTestInterface()
    games = interface.extract_game_info_mock("dummy.pdf")

    assert len(games) == 2
    assert all(
        key in games[0]
        for key in [
            "date",
            "id",
            "time",
            "home_team",
            "away_team",
            "result",
            "location",
        ]
    )


def test_mock_agent_query():
    """Test mock agent query returns expected structure."""
    interface = MockTestInterface()
    response = interface.query_agent_mock("test query")

    assert "match_date" in response
    assert "team1_analysis" in response
    assert "team2_analysis" in response
    assert "prediction" in response
    assert isinstance(response["prediction"], dict)


def test_save_test_data(tmp_path):
    """Test saving test data to file."""
    interface = MockTestInterface()
    # Override test output dir for this test
    interface.config.test_output_dir = str(tmp_path)

    games = [{"test": "data"}]
    output_file = interface.save_test_data(games)

    assert output_file.exists()
    with open(output_file) as f:
        saved_data = json.load(f)
    assert saved_data == games
