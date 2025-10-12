#!/usr/bin/env python3
"""
Manual integration test script for PDFProcessor.

This script tests PDF processing with REAL AWS services (Bedrock + DynamoDB).
For automated unit tests with mocked services, see tests/test_pdf_processor.py

Usage:
    uv run python scripts/test_pdf_processor.py data/samples/sample-schedule.pdf

Prerequisites:
    1. AWS SSO authentication: aws sso login --profile <your-profile>
    2. DynamoDB table created (see tests/test_data_utils.py for setup)
    3. Bedrock access enabled in your AWS account

This script:
    - Reads the PDF file
    - Extracts game data using Bedrock Claude Sonnet 4.5
    - Stores results in DynamoDB
    - Displays extracted games
"""

import sys
import json
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from pdf_processor import PDFProcessor
from config import Config


class TestConfig(Config):
    """Test configuration using GameData-Test table."""

    def __init__(self):
        super().__init__()
        self.DYNAMODB_TABLE_NAME = "GameData-Test"


def main():
    if len(sys.argv) < 2:
        print("Usage: uv run python scripts/test_pdf_processor.py <pdf_file_path>")
        print("\nExample:")
        print(
            "  uv run python scripts/test_pdf_processor.py data/samples/sample-schedule.pdf"
        )
        print("\nPrerequisites:")
        print("  1. AWS SSO login: aws sso login --profile <your-profile>")
        print("  2. DynamoDB table 'GameData' must exist")
        print("  3. Bedrock access enabled in your AWS account")
        sys.exit(1)

    pdf_path = sys.argv[1]
    config = TestConfig()

    print(f"\n{'='*60}")
    print("PDF Processor Test")
    print(f"{'='*60}\n")

    print(f"Processing: {pdf_path}")
    print(f"Using model: {config.CLAUDE_MODEL}")
    print(f"Region: {config.aws_region}\n")

    try:
        # Initialize processor
        processor = PDFProcessor()

        # Extract games from PDF
        print("Extracting games from PDF...")
        games = processor.extract_games_from_pdf_path(pdf_path)

        # Store in DynamoDB
        from data_utils import DataManager

        data_manager = DataManager(config)
        timestamp = data_manager.store_games_data(games)
        print(f"✓ Stored {len(games)} games with timestamp: {timestamp}")

        # Display results
        print(f"\n{'='*60}")
        print(f"✓ Successfully extracted {len(games)} games")
        print(f"{'='*60}\n")

        # Show first 5 games
        print("Sample games (first 5):\n")
        for i, game in enumerate(games[:5], 1):
            print(f"{i}. {game['date']} at {game['time']}")
            print(f"   {game['home_team']}")
            print("   vs")
            print(f"   {game['away_team']}")
            if game["result"]:
                print(f"   Result: {game['result']}")
            else:
                print("   Status: Scheduled")
            print(f"   Location: {game['location']}")
            print()

        if len(games) > 5:
            print(f"... and {len(games) - 5} more games\n")

        # Save to JSON for inspection
        output_dir = Path("test_output")
        output_dir.mkdir(exist_ok=True)
        output_file = output_dir / "extracted_games.json"

        with open(output_file, "w") as f:
            json.dump(games, f, indent=2)

        print(f"✓ Full results saved to: {output_file}")
        print(f"\n{'='*60}")
        print("Test completed successfully!")
        print(f"{'='*60}\n")

    except FileNotFoundError as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure the PDF file exists at the specified path.")
        sys.exit(1)

    except ValueError as e:
        print(f"\n❌ Processing Error: {e}")
        print("\nPossible causes:")
        print(
            "  - AWS SSO session expired (run: aws sso login --profile <your-profile>)"
        )
        print("  - Bedrock access not enabled")
        print("  - DynamoDB table doesn't exist")
        print("  - Invalid PDF format")
        sys.exit(1)

    except Exception as e:
        print(f"\n❌ Unexpected Error: {e}")
        print("\nPlease check:")
        print("  - AWS credentials are configured")
        print("  - You have necessary AWS permissions")
        print("  - Network connectivity to AWS")
        sys.exit(1)


if __name__ == "__main__":
    main()
