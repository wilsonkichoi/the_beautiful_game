"""
Unit tests for PDFProcessor class.

These are automated unit tests with mocked AWS services (no real AWS calls).
For manual integration testing with real AWS services, use scripts/test_pdf_processor.py

Run with: uv run pytest tests/test_pdf_processor.py -v
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Add src to path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from pdf_processor import PDFProcessor
from config import Config


@pytest.fixture
def mock_config():
    """Create a mock config for testing."""
    config = Config()
    config.DYNAMODB_TABLE_NAME = "GameData-Test"
    config.S3_BUCKET_NAME = "test-bucket"
    return config


@pytest.fixture
def sample_games_data():
    """Sample games data for testing."""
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
    ]


@pytest.fixture
def mock_bedrock_streaming_response(sample_games_data):
    """Create a mock Bedrock streaming API response."""
    # Simulate streaming response chunks
    json_text = json.dumps(sample_games_data)
    chunks = [
        {"contentBlockDelta": {"delta": {"text": json_text[:50]}}},
        {"contentBlockDelta": {"delta": {"text": json_text[50:]}}},
    ]
    return {"stream": iter(chunks)}


class TestPDFProcessor:
    """Test PDFProcessor class."""

    @patch("pdf_processor.DataManager")
    @patch("pdf_processor.boto3")
    def test_init_creates_clients(self, mock_boto3, mock_dm, mock_config):
        """Test initialization creates necessary AWS clients."""
        mock_bedrock = Mock()
        mock_s3 = Mock()
        mock_boto3.client.side_effect = lambda service, **kwargs: (
            mock_bedrock if service == "bedrock-runtime" else mock_s3
        )

        processor = PDFProcessor(mock_config)

        # Verify clients were created
        assert processor.bedrock == mock_bedrock
        assert processor.s3 == mock_s3
        mock_boto3.client.assert_any_call(
            "bedrock-runtime", region_name=mock_config.aws_region
        )

    @patch("pdf_processor.boto3")
    def test_extract_game_info_success(
        self,
        mock_boto3,
        mock_config,
        sample_games_data,
        mock_bedrock_streaming_response,
    ):
        """Test successful game extraction from PDF."""
        # Setup mocks
        mock_bedrock = Mock()
        mock_bedrock.converse_stream.return_value = mock_bedrock_streaming_response
        mock_boto3.client.return_value = mock_bedrock

        # Create processor
        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        # Test extraction
        pdf_bytes = b"fake pdf content"
        games = processor.extract_game_info(pdf_bytes)

        # Verify results
        assert len(games) == 2
        assert games[0]["home_team"] == "FC Premier (CA) B2014 HB - Black"
        assert games[1]["result"] == ""

        # Verify Bedrock was called correctly
        mock_bedrock.converse_stream.assert_called_once()
        call_args = mock_bedrock.converse_stream.call_args
        assert call_args[1]["modelId"] == mock_config.CLAUDE_MODEL

    @patch("pdf_processor.boto3")
    def test_extract_game_info_empty_buffer(self, mock_boto3, mock_config):
        """Test extraction with empty PDF buffer."""
        processor = PDFProcessor(mock_config)

        with pytest.raises(ValueError, match="PDF buffer is empty"):
            processor.extract_game_info(b"")

    @patch("pdf_processor.boto3")
    def test_extract_game_info_invalid_json(self, mock_boto3, mock_config):
        """Test extraction with invalid JSON response."""
        # Setup mock with invalid JSON
        mock_bedrock = Mock()
        invalid_chunks = [{"contentBlockDelta": {"delta": {"text": "not valid json"}}}]
        mock_bedrock.converse_stream.return_value = {"stream": iter(invalid_chunks)}
        mock_boto3.client.return_value = mock_bedrock

        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        with pytest.raises(ValueError, match="Failed to parse LLM response"):
            processor.extract_game_info(b"fake pdf")

    @patch("pdf_processor.DataManager")
    @patch("pdf_processor.os.path.exists")
    @patch("pdf_processor.boto3")
    @patch("builtins.open", create=True)
    def test_extract_games_from_pdf_path_success(
        self,
        mock_open,
        mock_boto3,
        mock_exists,
        mock_dm,
        mock_config,
        sample_games_data,
        mock_bedrock_streaming_response,
    ):
        """Test successful PDF extraction from file path."""
        # Setup mocks
        mock_exists.return_value = True
        mock_bedrock = Mock()
        mock_bedrock.converse_stream.return_value = mock_bedrock_streaming_response
        mock_boto3.client.return_value = mock_bedrock

        mock_file = MagicMock()
        mock_file.read.return_value = b"fake pdf content"
        mock_open.return_value.__enter__.return_value = mock_file

        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        # Test extraction from file path
        games = processor.extract_games_from_pdf_path("test.pdf")

        # Verify results
        assert len(games) == 2
        assert games[0]["home_team"] == "FC Premier (CA) B2014 HB - Black"

    @patch("pdf_processor.boto3")
    def test_extract_games_from_pdf_path_file_not_found(self, mock_boto3, mock_config):
        """Test extraction with non-existent file."""
        processor = PDFProcessor(mock_config)

        with pytest.raises(FileNotFoundError):
            processor.extract_games_from_pdf_path("nonexistent.pdf")

    @patch("pdf_processor.boto3")
    def test_process_s3_pdf_success(
        self,
        mock_boto3,
        mock_config,
        sample_games_data,
        mock_bedrock_streaming_response,
    ):
        """Test successful S3 PDF processing."""
        # Setup mocks
        mock_bedrock = Mock()
        mock_bedrock.converse_stream.return_value = mock_bedrock_streaming_response

        mock_s3 = Mock()
        mock_s3.get_object.return_value = {
            "Body": MagicMock(read=lambda: b"fake pdf content")
        }

        mock_boto3.client.side_effect = lambda service, **kwargs: (
            mock_bedrock if service == "bedrock-runtime" else mock_s3
        )

        # Mock DataManager
        with patch("pdf_processor.DataManager") as mock_dm:
            mock_dm_instance = Mock()
            mock_dm_instance.store_games_data.return_value = "2025-01-01T12:00:00"
            mock_dm.return_value = mock_dm_instance

            processor = PDFProcessor(mock_config)
            processor.bedrock = mock_bedrock
            processor.s3 = mock_s3

            # Test S3 processing
            games = processor.process_s3_pdf("test-bucket", "schedule.pdf")

            # Verify results
            assert len(games) == 2
            mock_s3.get_object.assert_called_once_with(
                Bucket="test-bucket", Key="schedule.pdf"
            )

    @patch("pdf_processor.boto3")
    def test_extract_games_handles_markdown_json(
        self, mock_boto3, mock_config, sample_games_data
    ):
        """Test extraction handles JSON wrapped in markdown code blocks."""
        # Setup mock with markdown-wrapped JSON
        mock_bedrock = Mock()
        markdown_json = f"```json\n{json.dumps(sample_games_data)}\n```"
        markdown_chunks = [{"contentBlockDelta": {"delta": {"text": markdown_json}}}]
        mock_bedrock.converse_stream.return_value = {"stream": iter(markdown_chunks)}
        mock_boto3.client.return_value = mock_bedrock

        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        # Test extraction
        games = processor.extract_game_info(b"fake pdf")

        # Verify markdown was stripped and JSON parsed correctly
        assert len(games) == 2
        assert games[0]["home_team"] == "FC Premier (CA) B2014 HB - Black"

    @patch("pdf_processor.boto3")
    def test_extract_games_validates_data_structure(self, mock_boto3, mock_config):
        """Test that extracted data is validated against expected structure."""
        # Setup mock with invalid data (missing required fields)
        mock_bedrock = Mock()
        invalid_data = [
            {"date": "Saturday, September 06, 2025"}
        ]  # Missing other fields
        invalid_chunks = [
            {"contentBlockDelta": {"delta": {"text": json.dumps(invalid_data)}}}
        ]
        mock_bedrock.converse_stream.return_value = {"stream": iter(invalid_chunks)}
        mock_boto3.client.return_value = mock_bedrock

        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        # Test extraction with invalid data
        with pytest.raises(ValueError, match="validation"):
            processor.extract_game_info(b"fake pdf")

    @patch("pdf_processor.boto3")
    def test_extract_games_handles_bedrock_client_error(self, mock_boto3, mock_config):
        """Test handling of Bedrock API client errors."""
        from botocore.exceptions import ClientError

        # Setup mock to raise ClientError
        mock_bedrock = Mock()
        error_response = {
            "Error": {"Code": "ThrottlingException", "Message": "Rate exceeded"}
        }
        mock_bedrock.converse_stream.side_effect = ClientError(
            error_response, "converse_stream"
        )
        mock_boto3.client.return_value = mock_bedrock

        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        # Test extraction with Bedrock error
        with pytest.raises(ValueError, match="Bedrock API error.*ThrottlingException"):
            processor.extract_game_info(b"fake pdf")

    @patch("pdf_processor.boto3")
    def test_extract_games_handles_non_list_response(self, mock_boto3, mock_config):
        """Test handling when LLM returns non-list JSON."""
        # Setup mock with dict instead of list
        mock_bedrock = Mock()
        invalid_response = {"games": []}  # Dict instead of list
        invalid_chunks = [
            {"contentBlockDelta": {"delta": {"text": json.dumps(invalid_response)}}}
        ]
        mock_bedrock.converse_stream.return_value = {"stream": iter(invalid_chunks)}
        mock_boto3.client.return_value = mock_bedrock

        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        # Test extraction with non-list response
        with pytest.raises(ValueError, match="not a list"):
            processor.extract_game_info(b"fake pdf")

    @patch("pdf_processor.boto3")
    def test_process_s3_pdf_handles_s3_error(self, mock_boto3, mock_config):
        """Test handling of S3 client errors."""
        from botocore.exceptions import ClientError

        # Setup mocks
        mock_bedrock = Mock()
        mock_s3 = Mock()

        # S3 error
        error_response = {
            "Error": {
                "Code": "NoSuchKey",
                "Message": "The specified key does not exist",
            }
        }
        mock_s3.get_object.side_effect = ClientError(error_response, "get_object")

        mock_boto3.client.side_effect = lambda service, **kwargs: (
            mock_bedrock if service == "bedrock-runtime" else mock_s3
        )

        processor = PDFProcessor(mock_config)
        processor.s3 = mock_s3

        # Test S3 processing with error
        with pytest.raises(ValueError, match="S3 error"):
            processor.process_s3_pdf("test-bucket", "nonexistent.pdf")

    @patch("pdf_processor.boto3")
    def test_extract_games_verifies_required_fields(
        self, mock_boto3, mock_config, sample_games_data
    ):
        """Test that extracted games have all required fields."""
        # Setup mock with valid data
        mock_bedrock = Mock()
        valid_chunks = [
            {"contentBlockDelta": {"delta": {"text": json.dumps(sample_games_data)}}}
        ]
        mock_bedrock.converse_stream.return_value = {"stream": iter(valid_chunks)}
        mock_boto3.client.return_value = mock_bedrock

        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        # Test extraction
        games = processor.extract_game_info(b"fake pdf")

        # Verify all required fields are present
        required_fields = [
            "date",
            "time",
            "home_team",
            "away_team",
            "result",
            "location",
        ]
        for game in games:
            for field in required_fields:
                assert field in game, f"Missing required field: {field}"
                assert isinstance(game[field], str), f"Field {field} must be string"

    @patch("pdf_processor.boto3")
    def test_extract_games_handles_empty_result_for_unplayed_games(
        self, mock_boto3, mock_config, sample_games_data
    ):
        """Test that unplayed games have empty string for result."""
        # Setup mock
        mock_bedrock = Mock()
        valid_chunks = [
            {"contentBlockDelta": {"delta": {"text": json.dumps(sample_games_data)}}}
        ]
        mock_bedrock.converse_stream.return_value = {"stream": iter(valid_chunks)}
        mock_boto3.client.return_value = mock_bedrock

        processor = PDFProcessor(mock_config)
        processor.bedrock = mock_bedrock

        # Test extraction
        games = processor.extract_game_info(b"fake pdf")

        # Verify unplayed game has empty result
        unplayed_game = games[1]
        assert unplayed_game["result"] == ""

        # Verify played game has non-empty result
        played_game = games[0]
        assert played_game["result"] == "4-4"
