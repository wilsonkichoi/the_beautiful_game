#!/usr/bin/env python3
"""
Check Current Data Version Script

This script shows the current data version and timestamp.
"""

import boto3
import os
from datetime import datetime
from typing import Optional


def find_games_table(profile: Optional[str] = None) -> Optional[str]:
    """Find the DynamoDB table for game data (task 10.1: simplified naming)."""
    session = boto3.Session(profile_name=profile) if profile else boto3.Session()
    dynamodb = session.client("dynamodb")
    sts = session.client("sts")
    
    # Get account ID suffix
    try:
        account_id = sts.get_caller_identity()["Account"]
        account_suffix = account_id[-8:]
    except Exception as e:
        print(f"Error getting account ID: {e}")
        return None

    # Expected table name pattern (task 10.1)
    expected_table = f"soccer-analytics-{account_suffix}-games"

    try:
        # Try the expected table name first
        dynamodb.describe_table(TableName=expected_table)
        return expected_table
    except:
        pass

    # Search for tables matching the pattern
    try:
        tables = dynamodb.list_tables()
        for table_name in tables["TableNames"]:
            if (
                f"soccer-analytics-{account_suffix}" in table_name
                and "games" in table_name.lower()
            ):
                return table_name
    except Exception as e:
        print(f"Error searching for tables: {e}")

    return None


def get_current_data_version(
    table_name: str, profile: Optional[str] = None
) -> Optional[dict]:
    """Get the current data version from DynamoDB."""
    session = boto3.Session(profile_name=profile) if profile else boto3.Session()
    dynamodb = session.resource("dynamodb")

    try:
        table = dynamodb.Table(table_name)

        # Get the LATEST version
        response = table.get_item(Key={"version": "LATEST"})

        if "Item" in response:
            return response["Item"]
        else:
            return None

    except Exception as e:
        print(f"Error getting data version: {e}")
        return None


def main():
    """Main function (task 10.1: simplified parameters)."""
    import argparse

    parser = argparse.ArgumentParser(description="Check current data version")
    parser.add_argument("--profile", help="AWS profile to use")
    parser.add_argument(
        "--table", help="DynamoDB table name (auto-discovered if not provided)"
    )

    args = parser.parse_args()

    print("🔧 Configuration:")
    print(f"   AWS Profile: {args.profile or 'default'}")
    print()

    # Find or use table
    table_name = args.table
    if not table_name:
        print("🔍 Auto-discovering DynamoDB table...")
        table_name = find_games_table(args.profile)

        if not table_name:
            print("❌ Error: Could not find DynamoDB table for game data")
            print("💡 Make sure you have deployed the infrastructure with CDK")
            print("💡 Or specify table name with --table option")
            return

        print(f"✅ Found table: {table_name}")

    # Get current data version
    print("\n📊 Checking current data version...")
    current_data = get_current_data_version(table_name, args.profile)

    if not current_data:
        print("❌ No data found in table")
        print("💡 Upload a PDF schedule to populate data")
        return

    # Display data information
    print("✅ Current Data Version:")
    print(f"   Version: {current_data.get('version', 'unknown')}")

    if "timestamp" in current_data:
        timestamp = current_data["timestamp"]
        try:
            # Parse timestamp if it's a string
            if isinstance(timestamp, str):
                dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                print(f"   Last Updated: {dt.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            else:
                print(f"   Last Updated: {timestamp}")
        except:
            print(f"   Last Updated: {timestamp}")

    if "games_data" in current_data:
        games = current_data["games_data"]
        if isinstance(games, list):
            print(f"   Total Games: {len(games)}")

            # Count completed vs scheduled games
            completed = sum(1 for game in games if game.get("result", "").strip())
            scheduled = len(games) - completed
            print(f"   Completed Games: {completed}")
            print(f"   Scheduled Games: {scheduled}")

            # Show date range
            if games:
                dates = [game.get("date", "") for game in games if game.get("date")]
                if dates:
                    print(f"   Date Range: {min(dates)} to {max(dates)}")
        else:
            print(f"   Games Data: {type(games)} (unexpected format)")

    if "source_file" in current_data:
        print(f"   Source File: {current_data['source_file']}")

    print("\n🎯 Analytics will use this data version for all queries")
    print("💡 Upload a new PDF to create a new version")


if __name__ == "__main__":
    main()
