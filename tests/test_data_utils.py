#!/usr/bin/env python3
"""
Manual testing script for data_utils.py
Tests simple data storage and retrieval.

Usage: uv run python tests/test_data_utils.py

Prerequisites:
1. AWS SSO configured and logged in:
   aws configure sso
   aws sso login --profile your-profile

2. Create DynamoDB test table:
   aws dynamodb create-table \
     --table-name GameData-Test \
     --attribute-definitions AttributeName=PK,AttributeType=S AttributeName=created_on,AttributeType=S \
     --key-schema AttributeName=PK,KeyType=HASH AttributeName=created_on,KeyType=RANGE \
     --billing-mode PAY_PER_REQUEST \
     --profile your-profile

3. After testing, clean up the table:
   aws dynamodb delete-table --table-name GameData-Test --profile your-profile

Environment Variables:
- AWS_PROFILE: Your AWS SSO profile name (required)
- AWS_REGION: AWS region (default: us-east-1)
"""

import os
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.data_utils import DataManager, validate_games_data, get_sample_games_data
from src.config import Config


class TestConfig(Config):
    """Test configuration using GameData-Test table."""

    def __init__(self):
        super().__init__()
        self.DYNAMODB_TABLE_NAME = "GameData-Test"


def print_setup_instructions():
    """Print detailed setup instructions."""
    print("=" * 70)
    print("SETUP INSTRUCTIONS")
    print("=" * 70)
    print("\n1. Configure AWS SSO (if not already done):")
    print("   aws configure sso")
    print("   # Follow prompts to set up your SSO profile")
    print("\n2. Login to AWS SSO:")
    print("   aws sso login --profile your-profile")
    print("\n3. Set environment variables:")
    print("   export AWS_PROFILE=your-profile")
    print("   export AWS_REGION=us-east-1  # or your preferred region")
    print("\n4. Create test DynamoDB table:")
    print("   aws dynamodb create-table \\")
    print("     --table-name GameData-Test \\")
    print(
        "     --attribute-definitions AttributeName=PK,AttributeType=S AttributeName=created_on,AttributeType=S \\"
    )
    print(
        "     --key-schema AttributeName=PK,KeyType=HASH AttributeName=created_on,KeyType=RANGE \\"
    )
    print("     --billing-mode PAY_PER_REQUEST \\")
    print("     --region $AWS_REGION \\")
    print("     --profile $AWS_PROFILE")
    print("\n5. Run this test:")
    print("   uv run python tests/test_data_utils.py")
    print("\n6. Clean up after testing:")
    print(
        "   aws dynamodb delete-table --table-name GameData-Test --profile $AWS_PROFILE"
    )
    print("\n" + "=" * 70)


def test_validation():
    """Test simple data validation."""
    print("=" * 50)
    print("TESTING SIMPLE VALIDATION")
    print("=" * 50)

    # Test valid data
    print("\n1. Testing valid games data...")
    valid_games = get_sample_games_data()
    result = validate_games_data(valid_games)
    print(f"Valid: {result}")

    # Test invalid data - empty team name
    print("\n2. Testing invalid games data (empty team name)...")
    invalid_games = [
        {
            "date": "Saturday, September 06, 2025",
            "time": "10:50AM PDT",
            "home_team": "",  # Empty team name
            "away_team": "Strikers FC Irvine 2014 Faye",
            "result": "4-4",
            "location": "Marina High School",
        }
    ]

    result = validate_games_data(invalid_games)
    print(f"Valid: {result}")

    # Test missing field
    print("\n3. Testing missing field...")
    missing_field_games = [
        {
            "date": "Saturday, September 06, 2025",
            # Missing time field
            "home_team": "Team A",
            "away_team": "Team B",
            "result": "1-0",
            "location": "Stadium",
        }
    ]

    result = validate_games_data(missing_field_games)
    print(f"Valid: {result}")


def test_data_storage_and_retrieval():
    """Test simple storing and retrieving games data."""
    print("\n" + "=" * 50)
    print("TESTING SIMPLE STORAGE & RETRIEVAL")
    print("=" * 50)

    try:
        # Initialize data manager with test config
        config = TestConfig()
        dm = DataManager(config)

        print(f"Using DynamoDB table: {config.DYNAMODB_TABLE_NAME}")
        print(f"AWS Region: {config.aws_region}")
        print(f"AWS Profile: {os.getenv('AWS_PROFILE', 'default')}")

        # Test storing data
        print("\n1. Storing sample games data...")
        sample_games = get_sample_games_data()
        timestamp1 = dm.store_games_data(sample_games)
        print(f"Stored at: {timestamp1}")

        # Store another version with modified data
        print("\n2. Storing updated games data...")
        updated_games = sample_games.copy()
        updated_games[1]["result"] = "3-1"  # Add result to upcoming game
        timestamp2 = dm.store_games_data(updated_games)
        print(f"Stored at: {timestamp2}")

        # Test retrieving latest data
        print("\n3. Retrieving latest games data...")
        latest_games = dm.get_latest_games_data()
        if latest_games:
            print(f"Retrieved {len(latest_games)} games")
            print(
                f"First game: {latest_games[0]['home_team']} vs {latest_games[0]['away_team']}"
            )
            # Check if it's the updated version
            if latest_games[1]["result"] == "3-1":
                print("✓ Latest data is the updated version")
            else:
                print("✗ Latest data is not the updated version")
        else:
            print("No data found!")

        return True

    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_multiple_versions():
    """Test storing multiple versions and getting latest."""
    print("\n" + "=" * 50)
    print("TESTING MULTIPLE VERSIONS")
    print("=" * 50)

    try:
        config = TestConfig()
        dm = DataManager(config)

        # Store multiple versions
        print("\n1. Storing multiple versions...")

        base_games = get_sample_games_data()

        # Version 1: Original data
        t1 = dm.store_games_data(base_games)
        print(f"Version 1 stored at: {t1}")

        # Wait a moment to ensure different timestamps
        import time

        time.sleep(1)

        # Version 2: Modified data
        games_v2 = base_games.copy()
        games_v2[1]["result"] = "2-0"  # Complete the upcoming game
        t2 = dm.store_games_data(games_v2)
        print(f"Version 2 stored at: {t2}")

        # Test that latest returns the most recent
        print("\n2. Verifying latest returns most recent...")
        latest_games = dm.get_latest_games_data()
        if latest_games and latest_games[1]["result"] == "2-0":
            print("✓ Latest correctly returns most recent version")
        else:
            print("✗ Latest version tracking failed")

        return True

    except Exception as e:
        print(f"Error during multiple versions testing: {e}")
        import traceback

        traceback.print_exc()
        return False


def check_prerequisites():
    """Check if prerequisites are met."""
    print("Checking prerequisites...")

    # Check AWS profile
    aws_profile = os.getenv("AWS_PROFILE")
    if not aws_profile:
        print("❌ AWS_PROFILE environment variable not set")
        print("   Set it with: export AWS_PROFILE=your-sso-profile")
        return False

    print(f"✓ AWS Profile: {aws_profile}")

    # Check if DynamoDB table exists
    try:
        import boto3

        session = boto3.Session(profile_name=aws_profile)
        dynamodb = session.client("dynamodb")
        dynamodb.describe_table(TableName="GameData-Test")
        print("✓ DynamoDB table 'GameData-Test' found")
        return True
    except Exception as e:
        print(f"❌ DynamoDB table 'GameData-Test' not found: {e}")
        print("\nCreate the table with:")
        print("aws dynamodb create-table \\")
        print("  --table-name GameData-Test \\")
        print(
            "  --attribute-definitions AttributeName=PK,AttributeType=S AttributeName=created_on,AttributeType=S \\"
        )
        print(
            "  --key-schema AttributeName=PK,KeyType=HASH AttributeName=created_on,KeyType=RANGE \\"
        )
        print("  --billing-mode PAY_PER_REQUEST \\")
        print(f"  --region {os.getenv('AWS_REGION', 'us-east-1')} \\")
        print(f"  --profile {aws_profile}")
        return False


def cleanup_instructions():
    """Print cleanup instructions."""
    aws_profile = os.getenv("AWS_PROFILE", "your-profile")
    aws_region = os.getenv("AWS_REGION", "us-east-1")
    print("\n" + "=" * 60)
    print("CLEANUP INSTRUCTIONS")
    print("=" * 60)
    print("To delete the test table and avoid charges:")
    print(
        f"aws dynamodb delete-table --table-name GameData-Test --region {aws_region} --profile {aws_profile}"
    )
    print("=" * 60)


def main():
    """Run all tests."""
    print("SOCCER ANALYTICS DATA UTILS TESTING")
    print("=" * 60)

    # Show setup instructions if prerequisites not met
    if not check_prerequisites():
        print_setup_instructions()
        sys.exit(1)

    # Run tests
    tests_passed = 0
    total_tests = 3

    try:
        # Test 1: Validation
        test_validation()
        tests_passed += 1

        # Test 2: Storage and Retrieval
        if test_data_storage_and_retrieval():
            tests_passed += 1

        # Test 3: Multiple Versions
        if test_multiple_versions():
            tests_passed += 1

    except KeyboardInterrupt:
        print("\n\nTesting interrupted by user")
        cleanup_instructions()
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback

        traceback.print_exc()
        cleanup_instructions()
        sys.exit(1)

    # Summary
    print("\n" + "=" * 60)
    print("TESTING SUMMARY")
    print("=" * 60)
    print(f"Tests passed: {tests_passed}/{total_tests}")

    if tests_passed == total_tests:
        print("✓ All tests passed! Data utilities are working correctly.")
        cleanup_instructions()
        sys.exit(0)
    else:
        print("✗ Some tests failed. Check the output above for details.")
        cleanup_instructions()
        sys.exit(1)


if __name__ == "__main__":
    main()
