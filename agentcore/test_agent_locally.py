#!/usr/bin/env python3
"""
Local testing script for Soccer Analytics Agent
Based on: https://aws.github.io/bedrock-agentcore-starter-toolkit/user-guide/runtime/quickstart.html#step-3-test-locally
"""

import json
import sys
import os

# Add parent directory to path to import from src/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

# Test the agent function directly before deploying
if __name__ == "__main__":
    print("🧪 Testing Soccer Analytics Agent Locally")
    print("=" * 50)

    try:
        # Load runtime config (table names from CDK deployment)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        config_path = os.path.join(script_dir, "runtime_config.json")
        
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                runtime_config = json.load(f)
            
            # Set environment variables for table names
            if "rate_limits_table_name" in runtime_config:
                os.environ["RATE_LIMITS_TABLE_NAME"] = runtime_config["rate_limits_table_name"]
                print(f"✅ Using rate limits table: {runtime_config['rate_limits_table_name']}")
            
            if "games_table_name" in runtime_config:
                os.environ["GAMES_TABLE_NAME"] = runtime_config["games_table_name"]
                print(f"✅ Using games table: {runtime_config['games_table_name']}")
        else:
            print("⚠️  No runtime_config.json found - using default table names")
            print("   Run 'uv run python deploy_agent.py' first to create runtime config")
        
        # Import after path is set
        from soccer_agent import SoccerAnalyticsAgent
        from config import Config

        print("\n✅ Imports successful")

        # Create agent
        print("📦 Creating agent...")
        config = Config()
        agent = SoccerAnalyticsAgent(config=config)

        print(f"✅ Agent created with {agent.llm_provider} LLM")

        # Create a test payload
        test_query = "predict next LBFC game"

        print(f"\n📝 Test Query: {test_query}")
        print("\n⏳ Processing...\n")

        # Call the agent directly
        result = agent.analyze_query(test_query)

        # Print the result
        print("✅ Result:")
        print(json.dumps(result, indent=2))

        # Check for errors
        if "error" in result:
            print("\n❌ Agent returned an error")
            sys.exit(1)
        else:
            print("\n✅ Agent test successful!")
            print("\n💡 Next step: Deploy to AWS with 'uv run python deploy_agent.py'")
            sys.exit(0)

    except Exception as e:
        print(f"\n❌ Error testing agent: {e}")
        import traceback

        traceback.print_exc()

        print("\n💡 Troubleshooting:")
        print(
            "   1. Ensure AWS SSO is configured: aws sso login --profile <your-profile>"
        )
        print(
            "   2. Check Bedrock access: aws bedrock list-foundation-models --region us-east-1"
        )
        print("   3. Verify DynamoDB table exists (task 2.2)")

        sys.exit(1)
