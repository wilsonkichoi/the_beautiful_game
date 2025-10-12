#!/usr/bin/env python3
"""
Manual Testing Interface for Soccer Analytics AI Agent

This script provides a command-line interface for testing PDF processing and agent queries
with REAL AWS services (Bedrock, DynamoDB, S3).

Usage:
    # Extract games from PDF
    uv run python scripts/manual_test.py extract <pdf_path>

    # Query the agent
    uv run python scripts/manual_test.py query "<query_text>"

    # Upload PDF to S3 and process
    uv run python scripts/manual_test.py upload <pdf_path>

    # Show latest game data
    uv run python scripts/manual_test.py show-data

    # Run full test workflow
    uv run python scripts/manual_test.py test-all <pdf_path>

Prerequisites:
    1. AWS SSO authentication: aws sso login --profile <your-profile>
    2. DynamoDB table created (GameData or GameData-Test)
    3. Bedrock access enabled in your AWS account
    4. Strands framework installed: pip install strands-agents

Examples:
    uv run python scripts/manual_test.py extract data/samples/sample-schedule.pdf
    uv run python scripts/manual_test.py query "predict next LBFC game"
    uv run python scripts/manual_test.py test-all data/samples/sample-schedule.pdf

Requirements Addressed:
    - 3.7: Provide extract_game_info(pdf_file_buffer) for local testing
    - 3.8: Provide upload_pdf(file_path) for command-line testing
    - 3.9: Save JSON output for extracted game data inspection
    - 3.10: Include error handling and user-friendly error messages
"""

import sys
import json
import argparse
from pathlib import Path
from typing import List, Dict, Optional

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from pdf_processor import PDFProcessor
from soccer_agent import SoccerAnalyticsAgent
from data_utils import DataManager
from config import Config


class Colors:
    """ANSI color codes for terminal output."""

    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"


class ManualTestInterface:
    """Command-line interface for manual testing of PDF processing and agent queries."""

    def __init__(self, use_test_table: bool = False):
        """
        Initialize the test interface.

        Args:
            use_test_table: If True, use GameData-Test table instead of GameData
        """
        self.config = Config()
        if use_test_table:
            self.config.DYNAMODB_TABLE_NAME = "GameData-Test"

        self.pdf_processor = PDFProcessor(self.config)
        self.data_manager = DataManager(self.config)
        self.output_dir = Path("test_output")
        self.output_dir.mkdir(exist_ok=True)

    def print_header(self, title: str):
        """Print a formatted header."""
        print(f"\n{Colors.HEADER}{'=' * 70}{Colors.ENDC}")
        print(f"{Colors.HEADER}{Colors.BOLD}{title}{Colors.ENDC}")
        print(f"{Colors.HEADER}{'=' * 70}{Colors.ENDC}\n")

    def print_success(self, message: str):
        """Print a success message."""
        print(f"{Colors.OKGREEN}✓ {message}{Colors.ENDC}")

    def print_error(self, message: str):
        """Print an error message."""
        print(f"{Colors.FAIL}✗ {message}{Colors.ENDC}")

    def print_warning(self, message: str):
        """Print a warning message."""
        print(f"{Colors.WARNING}⚠ {message}{Colors.ENDC}")

    def print_info(self, message: str):
        """Print an info message."""
        print(f"{Colors.OKCYAN}ℹ {message}{Colors.ENDC}")

    def extract_games(self, pdf_path: str) -> Optional[List[dict]]:
        """
        Extract games from PDF file.

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of extracted game dictionaries or None on error
        """
        self.print_header("PDF Game Extraction Test")

        print(f"PDF File: {pdf_path}")
        print(f"Model: {self.config.CLAUDE_MODEL}")
        print(f"Region: {self.config.aws_region}")
        print(f"Table: {self.config.DYNAMODB_TABLE_NAME}\n")

        try:
            # Check file exists
            if not Path(pdf_path).exists():
                self.print_error(f"PDF file not found: {pdf_path}")
                return None

            # Extract games
            self.print_info("Extracting games from PDF...")
            games = self.pdf_processor.extract_games_from_pdf_path(pdf_path)

            # Store in DynamoDB
            self.print_info("Storing games in DynamoDB...")
            timestamp = self.data_manager.store_games_data(games)

            self.print_success(
                f"Extracted and stored {len(games)} games at {timestamp}"
            )

            # Save to JSON
            output_file = self.output_dir / "extracted_games.json"
            with open(output_file, "w") as f:
                json.dump(games, f, indent=2)

            self.print_success(f"Saved results to: {output_file}")

            # Display sample games
            print(f"\n{Colors.BOLD}Sample Games (first 5):{Colors.ENDC}\n")
            for i, game in enumerate(games[:5], 1):
                print(
                    f"{i}. {Colors.BOLD}{game['date']}{Colors.ENDC} at {game['time']}"
                )
                print(f"   {game['home_team']}")
                print("   vs")
                print(f"   {game['away_team']}")
                if game["result"]:
                    print(f"   {Colors.OKGREEN}Result: {game['result']}{Colors.ENDC}")
                else:
                    print(f"   {Colors.WARNING}Status: Scheduled{Colors.ENDC}")
                print(f"   Location: {game['location']}")
                print()

            if len(games) > 5:
                print(f"... and {len(games) - 5} more games\n")

            return games

        except FileNotFoundError as e:
            self.print_error(f"File not found: {e}")
            self.print_info("Make sure the PDF file exists at the specified path")
            return None

        except ValueError as e:
            self.print_error(f"Processing error: {e}")
            self.print_info("\nPossible causes:")
            print(
                "  • AWS SSO session expired (run: aws sso login --profile <your-profile>)"
            )
            print("  • Bedrock access not enabled")
            print("  • DynamoDB table doesn't exist")
            print("  • Invalid PDF format")
            return None

        except Exception as e:
            self.print_error(f"Unexpected error: {e}")
            self.print_info("\nPlease check:")
            print("  • AWS credentials are configured")
            print("  • You have necessary AWS permissions")
            print("  • Network connectivity to AWS")
            return None

    def query_agent(
        self, query: str, games_data: Optional[List[dict]] = None
    ) -> Optional[Dict]:
        """
        Query the soccer analytics agent.

        Args:
            query: User query string
            games_data: Optional game data (fetches latest if None)

        Returns:
            Agent response dictionary or None on error
        """
        self.print_header("Agent Query Test")

        print(f"Query: {Colors.BOLD}{query}{Colors.ENDC}")
        print(f"Table: {self.config.DYNAMODB_TABLE_NAME}\n")

        try:
            # Initialize agent
            self.print_info("Initializing agent...")
            agent = SoccerAnalyticsAgent(self.config)

            # Get game data if not provided
            if games_data is None:
                self.print_info("Fetching latest game data from DynamoDB...")
                games_data = self.data_manager.get_latest_games_data()

                if not games_data:
                    self.print_error("No game data available")
                    self.print_info(
                        "Run 'extract' command first to load game data from PDF"
                    )
                    return None

                self.print_success(f"Loaded {len(games_data)} games")

            # Execute query
            self.print_info("Analyzing query...")
            result = agent.analyze_query(query, games_data)

            # Display result
            print(f"\n{Colors.BOLD}Agent Response:{Colors.ENDC}\n")
            print(f"{Colors.OKGREEN}{result['result']}{Colors.ENDC}\n")

            print(f"{Colors.BOLD}Metadata:{Colors.ENDC}")
            print(f"  LLM Provider: {result['llm_provider']}")
            print(f"  Timestamp: {result['timestamp']}")
            print(f"  Games Analyzed: {len(games_data)}")

            # Save to JSON
            output_file = self.output_dir / "agent_response.json"
            with open(output_file, "w") as f:
                json.dump(result, f, indent=2)

            self.print_success(f"\nSaved response to: {output_file}")

            return result

        except ValueError as e:
            self.print_error(f"Query error: {e}")
            self.print_info("\nPossible causes:")
            print("  • Agent not properly initialized")
            print("  • No game data available")
            print("  • LLM API error")
            print("  • Invalid query format")
            return None

        except Exception as e:
            self.print_error(f"Unexpected error: {e}")
            self.print_info("\nPlease check:")
            print("  • Strands framework is installed (pip install strands-agents)")
            print("  • AWS credentials are configured")
            print("  • LLM API keys are set (if using Gemini/OpenAI)")
            return None

    def show_data(self):
        """Display current game data from DynamoDB."""
        self.print_header("Current Game Data")

        print(f"Table: {self.config.DYNAMODB_TABLE_NAME}\n")

        try:
            # Fetch latest data
            self.print_info("Fetching latest game data...")
            games_data = self.data_manager.get_latest_games_data()

            if not games_data:
                self.print_warning("No game data available")
                self.print_info(
                    "Run 'extract' command to load game data from a PDF file"
                )
                return

            self.print_success(f"Found {len(games_data)} games")

            # Display summary
            print(f"\n{Colors.BOLD}Data Summary:{Colors.ENDC}\n")

            # Count completed vs scheduled games
            completed = sum(1 for g in games_data if g.get("result"))
            scheduled = len(games_data) - completed

            print(f"  Total Games: {len(games_data)}")
            print(f"  Completed: {completed}")
            print(f"  Scheduled: {scheduled}")

            # Extract unique teams
            teams = set()
            for game in games_data:
                teams.add(game.get("home_team", ""))
                teams.add(game.get("away_team", ""))

            print(f"  Teams: {len(teams)}")

            # Show sample games
            print(f"\n{Colors.BOLD}Sample Games (first 5):{Colors.ENDC}\n")
            for i, game in enumerate(games_data[:5], 1):
                print(
                    f"{i}. {game['date']} - {game['home_team']} vs {game['away_team']}"
                )
                if game.get("result"):
                    print(f"   Result: {game['result']}")
                else:
                    print("   Status: Scheduled")

            if len(games_data) > 5:
                print(f"\n... and {len(games_data) - 5} more games")

            # Save to JSON
            output_file = self.output_dir / "current_games.json"
            with open(output_file, "w") as f:
                json.dump(games_data, f, indent=2)

            self.print_success(f"\nSaved data to: {output_file}")

        except Exception as e:
            self.print_error(f"Error fetching data: {e}")
            self.print_info("\nPlease check:")
            print("  • DynamoDB table exists")
            print("  • AWS credentials are configured")
            print("  • You have read permissions for DynamoDB")

    def test_all(self, pdf_path: str):
        """
        Run complete test workflow: extract, store, and query.

        Args:
            pdf_path: Path to PDF file
        """
        self.print_header("Complete Test Workflow")

        print(f"PDF File: {pdf_path}")
        print(f"Table: {self.config.DYNAMODB_TABLE_NAME}\n")

        # Step 1: Extract games
        print(f"{Colors.BOLD}Step 1: Extract Games from PDF{Colors.ENDC}\n")
        games = self.extract_games(pdf_path)

        if not games:
            self.print_error("Failed to extract games. Aborting test.")
            return

        # Step 2: Query agent
        print(f"\n{Colors.BOLD}Step 2: Query Agent{Colors.ENDC}\n")
        test_query = "Analyze the upcoming games and provide insights"
        result = self.query_agent(test_query, games)

        if not result:
            self.print_error("Failed to query agent. Test incomplete.")
            return

        # Success summary
        self.print_header("Test Summary")
        self.print_success(f"Extracted {len(games)} games from PDF")
        self.print_success("Successfully queried agent")
        self.print_success(f"Results saved to {self.output_dir}/")
        print(f"\n{Colors.OKGREEN}All tests passed!{Colors.ENDC}\n")


def main():
    """Main entry point for the manual test interface."""
    parser = argparse.ArgumentParser(
        description="Manual Testing Interface for Soccer Analytics AI Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract games from PDF
  uv run python scripts/manual_test.py extract data/samples/sample-schedule.pdf
  
  # Query the agent
  uv run python scripts/manual_test.py query "predict next LBFC game"
  
  # Show current game data
  uv run python scripts/manual_test.py show-data
  
  # Run complete test workflow
  uv run python scripts/manual_test.py test-all data/samples/sample-schedule.pdf

Prerequisites:
  1. AWS SSO login: aws sso login --profile <your-profile>
  2. DynamoDB table created (GameData or GameData-Test)
  3. Bedrock access enabled
  4. Strands installed: pip install strands-agents
        """,
    )

    parser.add_argument(
        "command",
        choices=["extract", "query", "show-data", "test-all"],
        help="Command to execute",
    )
    parser.add_argument("argument", nargs="?", help="Command argument (path or query)")
    parser.add_argument(
        "--test-table",
        action="store_true",
        help="Use GameData-Test table instead of GameData",
    )

    args = parser.parse_args()

    # Validate arguments
    if args.command in ["extract", "test-all"] and not args.argument:
        print(f"Error: '{args.command}' command requires a PDF file path")
        parser.print_help()
        sys.exit(1)

    if args.command == "query" and not args.argument:
        print("Error: 'query' command requires a query string")
        parser.print_help()
        sys.exit(1)

    # Initialize interface
    interface = ManualTestInterface(use_test_table=args.test_table)

    # Execute command
    try:
        if args.command == "extract":
            result = interface.extract_games(args.argument)
            sys.exit(0 if result else 1)

        elif args.command == "query":
            result = interface.query_agent(args.argument)
            sys.exit(0 if result else 1)

        elif args.command == "show-data":
            interface.show_data()
            sys.exit(0)

        elif args.command == "test-all":
            interface.test_all(args.argument)
            sys.exit(0)

    except KeyboardInterrupt:
        print(f"\n\n{Colors.WARNING}Test interrupted by user{Colors.ENDC}")
        sys.exit(130)

    except Exception as e:
        print(f"\n{Colors.FAIL}Unexpected error: {e}{Colors.ENDC}")
        sys.exit(1)


if __name__ == "__main__":
    main()
