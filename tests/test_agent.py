#!/usr/bin/env python3
"""
Manual test script for Soccer Analytics Agent.

Usage:
    uv run python tests/test_agent.py "predict next LBFC game"
    
Prerequisites:
    - AWS SSO authentication: aws sso login --profile <your-profile>
    - OR GOOGLE_API_KEY environment variable for Gemini fallback
    - OR OPENAI_API_KEY environment variable for GPT-4o fallback
    - Game data in DynamoDB (upload PDF first)

Requirements tested:
    - 1.1: Strands Agent with Bedrock Claude Sonnet 4.5
    - 1.4: Respond within 10 seconds
    - 2.1: Analyze team statistics and match predictions
    - 2.2: Provide structured analytics
"""

import sys
import time
import json
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from soccer_agent import SoccerAnalyticsAgent
from config import Config


def test_agent_query(query: str, llm_provider: str = None):
    """
    Test agent with a user query.
    
    Args:
        query: User query string
        llm_provider: Optional LLM provider override
    """
    print(f"\n{'='*60}")
    print(f"Testing Soccer Analytics Agent")
    print(f"{'='*60}\n")
    
    print(f"Query: {query}")
    print(f"LLM Provider: {llm_provider or 'default (claude)'}\n")
    
    try:
        # Initialize agent
        print("Initializing agent...")
        start_time = time.time()
        agent = SoccerAnalyticsAgent(llm_provider=llm_provider)
        init_time = time.time() - start_time
        print(f"✓ Agent initialized in {init_time:.2f}s\n")
        
        # Execute query
        print("Executing query...")
        query_start = time.time()
        result = agent.analyze_query(query)
        query_time = time.time() - query_start
        
        # Display results
        print(f"\n{'='*60}")
        print(f"Results (completed in {query_time:.2f}s)")
        print(f"{'='*60}\n")
        
        print(f"LLM Provider: {result['llm_provider']}")
        print(f"Data Version: {result['data_version']}")
        print(f"Timestamp: {result['timestamp']}\n")
        
        print("Analysis:")
        print("-" * 60)
        print(result['result'])
        print("-" * 60)
        
        # Check response time requirement (< 10 seconds)
        if query_time < 10:
            print(f"\n✓ Response time requirement met ({query_time:.2f}s < 10s)")
        else:
            print(f"\n⚠ Response time exceeded requirement ({query_time:.2f}s > 10s)")
        
        return result
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_with_sample_data():
    """Test agent with sample game data (no DynamoDB required)."""
    print(f"\n{'='*60}")
    print(f"Testing with Sample Data (No DynamoDB)")
    print(f"{'='*60}\n")
    
    # Sample game data
    sample_games = [
        {
            "date": "Saturday, September 06, 2025",
            "time": "10:50AM PDT",
            "home_team": "FC Premier (CA) B2014 HB - Black",
            "away_team": "Strikers FC Irvine 2014 Faye",
            "result": "4-4",
            "location": "Marina High School - Field SS1 9v9 Edinger"
        },
        {
            "date": "Sunday, October 05, 2025",
            "time": "12:25PM PDT",
            "home_team": "Culture FC B14 Blue",
            "away_team": "Laguna Beach Football Club LBFC B14 Black",
            "result": "",
            "location": "La Quinta High School - JV"
        },
        {
            "date": "Saturday, September 13, 2025",
            "time": "11:00AM PDT",
            "home_team": "Culture FC B14 Blue",
            "away_team": "FC Premier (CA) B2014 HB - Black",
            "result": "3-2",
            "location": "Marina High School - Field SS2"
        }
    ]
    
    try:
        agent = SoccerAnalyticsAgent()
        query = "predict next LBFC game"
        
        print(f"Query: {query}\n")
        print("Using sample game data...")
        
        start_time = time.time()
        result = agent.analyze_query(query, games_data=sample_games)
        query_time = time.time() - start_time
        
        print(f"\nAnalysis (completed in {query_time:.2f}s):")
        print("-" * 60)
        print(result['result'])
        print("-" * 60)
        
        return result
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Main test function."""
    if len(sys.argv) < 2:
        print("Usage:")
        print('  uv run python tests/test_agent.py "predict next LBFC game"')
        print('  uv run python tests/test_agent.py "How has FC Premier performed this season?"')
        print('  uv run python tests/test_agent.py --sample  # Test with sample data')
        print('  uv run python tests/test_agent.py --provider gemini "your query"  # Use Gemini')
        print("\nPrerequisites:")
        print("  - AWS SSO: aws sso login --profile <your-profile>")
        print("  - OR GOOGLE_API_KEY environment variable")
        print("  - OR OPENAI_API_KEY environment variable")
        sys.exit(1)
    
    # Check for sample data test
    if sys.argv[1] == "--sample":
        test_with_sample_data()
        return
    
    # Check for provider override
    llm_provider = None
    query_index = 1
    if sys.argv[1] == "--provider":
        if len(sys.argv) < 4:
            print("Error: --provider requires provider name and query")
            sys.exit(1)
        llm_provider = sys.argv[2]
        query_index = 3
    
    # Get query
    query = sys.argv[query_index]
    
    # Run test
    test_agent_query(query, llm_provider)


if __name__ == "__main__":
    main()
