"""
PDF Processing using Bedrock Claude Sonnet 4.5's native PDF reading capabilities.
Simple implementation - just extract games data from PDF and store in DynamoDB.

Requirements:
- 1.2: Use Bedrock Claude Sonnet 4.5's native PDF reading to parse and extract data
- 2.5: Extract data into specified Python structure
- 3.7: Provide extract_game_info(pdf_file_buffer) for local testing
- 3.8: Provide upload_pdf(file_path) for command-line testing
"""

import boto3
import json
import os
from typing import List, Optional
from botocore.exceptions import ClientError

try:
    # Try relative imports first (for when used as a package)
    from .config import Config
    from .data_utils import DataManager, validate_games_data
except ImportError:
    # Fall back to absolute imports from src/ (Lambda bundling - task 10.1)
    from src.config import Config
    from src.data_utils import DataManager, validate_games_data


class PDFProcessor:
    """Process PDF schedules using Bedrock Claude Sonnet 4.5's native PDF reading."""

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.bedrock = boto3.client(
            "bedrock-runtime", region_name=self.config.aws_region
        )
        self.s3 = boto3.client("s3", region_name=self.config.aws_region)
        self.data_manager = DataManager(config)

    def extract_game_info(self, pdf_file_buffer: bytes) -> List[dict]:
        """
        Extract game information from PDF buffer for local testing.

        Args:
            pdf_file_buffer: PDF file content as bytes

        Returns:
            List of game dictionaries with structure:
            {
                "date": "Saturday, September 06, 2025",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",  # or "" for unplayed games
                "location": "Marina High School - Field SS1 9v9 Edinger"
            }

        Raises:
            ValueError: If PDF is invalid or extraction fails
        """
        if not pdf_file_buffer:
            raise ValueError("PDF buffer is empty")

        try:
            games = self._extract_games_from_pdf(pdf_file_buffer)

            # Validate extracted data
            if not validate_games_data(games):
                raise ValueError("Extracted games data failed validation")

            return games

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "Unknown")
            error_msg = e.response.get("Error", {}).get("Message", str(e))
            raise ValueError(f"Bedrock API error ({error_code}): {error_msg}") from e
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse LLM response as JSON: {e}") from e
        except Exception as e:
            raise ValueError(f"PDF extraction failed: {e}") from e

    def extract_games_from_pdf_path(self, file_path: str) -> List[dict]:
        """
        Extract games from PDF for command-line testing.

        Args:
            file_path: Path to PDF file

        Returns:
            List of extracted game dictionaries

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If processing fails
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        # Read PDF file
        with open(file_path, "rb") as f:
            pdf_bytes = f.read()

        # Extract games
        games = self.extract_game_info(pdf_bytes)

        return games

    def process_s3_pdf(self, s3_bucket: str, s3_key: str) -> List[dict]:
        """
        Process PDF from S3 (for Lambda function use).

        Args:
            s3_bucket: S3 bucket name
            s3_key: S3 object key

        Returns:
            List of extracted game dictionaries

        Raises:
            ValueError: If processing fails
        """
        try:
            # Download PDF from S3
            response = self.s3.get_object(Bucket=s3_bucket, Key=s3_key)
            pdf_bytes = response["Body"].read()

            # Extract and store games
            games = self.extract_game_info(pdf_bytes)
            timestamp = self.data_manager.store_games_data(games)

            print(
                f"✓ Processed {s3_key} from {s3_bucket}: {len(games)} games stored at {timestamp}"
            )
            return games

        except ClientError as e:
            raise ValueError(f"S3 error: {e}") from e

    def _extract_games_from_pdf(self, pdf_bytes: bytes) -> List[dict]:
        """
        Use Bedrock Claude Sonnet 4.5 to directly read PDF and extract game data.

        Args:
            pdf_bytes: PDF content as bytes

        Returns:
            List of game dictionaries
        """
        # Prompt for Claude Sonnet 4.5 to extract structured game data
        prompt = """Extract soccer game data from this PDF schedule into python dictionary in JSON format.

Your entire response must consist of a single JSON object. Do not include any surrounding text, explanations, or markdown code blocks (e.g., ```json).
Return ONLY this EXACT JSON structure (no additional text):
[
    {
        "date": "Saturday, September 06, 2025",
        "time": "10:50AM PDT",
        "home_team": "FC Premier (CA) B2014 HB - Black",
        "away_team": "Strikers FC Irvine 2014 Faye",
        "result": "4-4",
        "location": "Marina High School - Field SS1 9v9 Edinger"
    }
]

Rules:
- Use empty string "" for result if game not played yet
- Extract ALL games from ALL pages in the PDF
- Include full team names exactly as shown
- Keep location details complete
- Return valid JSON only, no markdown or explanations"""

        conversation = [
            {
                "role": "user",
                "content": [
                    {"text": prompt},
                    {
                        "document": {
                            "format": "pdf",
                            "name": "sample-schedule",
                            "source": {"bytes": pdf_bytes},
                        }
                    },
                ],
            }
        ]
        streaming_response = self.bedrock.converse_stream(
            modelId=self.config.CLAUDE_MODEL,
            messages=conversation,
            inferenceConfig={"maxTokens": 10000, "temperature": 0.0},
        )

        content_text = ""
        for chunk in streaming_response["stream"]:
            if "contentBlockDelta" in chunk:
                text = chunk["contentBlockDelta"]["delta"]["text"]
                content_text += text
                print(text, end="")

        # Extract JSON from response (handle markdown code blocks if present)
        content_text = content_text.strip()
        if content_text.startswith("```json"):
            content_text = content_text[7:]  # Remove ```json
        if content_text.startswith("```"):
            content_text = content_text[3:]  # Remove ```
        if content_text.endswith("```"):
            content_text = content_text[:-3]  # Remove trailing ```
        content_text = content_text.strip()

        # Parse JSON
        games = json.loads(content_text)

        if not isinstance(games, list):
            raise ValueError("LLM response is not a list of games")

        return games
