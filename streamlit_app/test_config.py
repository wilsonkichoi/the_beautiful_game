#!/usr/bin/env python3
"""
Test configuration loading for Streamlit app.

This script tests that configuration can be loaded from:
1. CDK outputs file (cdk-outputs.json)
2. AgentCore details file (agentcore/agent_details.json)
3. Environment variables
4. .env file

Run from project root:
    uv run python streamlit_app/test_config.py
"""

import sys
from pathlib import Path

# Add parent directory to path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from streamlit_app.config_loader import ConfigLoader


def main():
    """Test configuration loading."""
    print("🧪 Testing Streamlit App Configuration")
    print("=" * 70)
    print()

    loader = ConfigLoader()

    # Test 1: Check file existence
    print("📁 Step 1: Checking Configuration Files")
    print("-" * 70)

    cdk_exists = loader.cdk_outputs_path.exists()
    agentcore_exists = loader.agentcore_details_path.exists()

    print(f"CDK Outputs: {'✅ Found' if cdk_exists else '❌ Not found'}")
    if cdk_exists:
        print(f"  Path: {loader.cdk_outputs_path}")
    else:
        print(f"  Expected: {loader.cdk_outputs_path}")
        print("  Run: cdk deploy --all --outputs-file cdk-outputs.json")

    print()
    print(
        f"AgentCore Details: {'✅ Found' if agentcore_exists else '❌ Not found'}"
    )
    if agentcore_exists:
        print(f"  Path: {loader.agentcore_details_path}")
    else:
        print(f"  Expected: {loader.agentcore_details_path}")
        print("  Run: uv run python agentcore/deploy_agent.py")

    print()

    # Test 2: Load configuration
    print("📋 Step 2: Loading Configuration")
    print("-" * 70)

    try:
        config = loader.get_config()
        loader.print_config_sources(config)
        print()

        # Test 3: Validate configuration
        print("✅ Step 3: Validating Configuration")
        print("-" * 70)

        is_valid, missing = loader.validate_config(config)

        if is_valid:
            print("✅ All required configuration is present!")
            print()
            print("🎉 Ready to run Streamlit app:")
            print("   uv run streamlit run streamlit_app/app.py")
            return 0
        else:
            print(f"❌ Missing required configuration: {', '.join(missing)}")
            print()
            print("📝 To fix, you can:")
            print()
            print("Option 1: Deploy infrastructure and AgentCore")
            print("  1. cdk deploy --all --outputs-file cdk-outputs.json")
            print("  2. uv run python agentcore/deploy_agent.py")
            print()
            print("Option 2: Set environment variables")
            print("  Create .env file with:")
            print("    COGNITO_USER_POOL_ID=...")
            print("    COGNITO_CLIENT_ID=...")
            print("    COGNITO_IDENTITY_POOL_ID=...")
            print("    AGENT_RUNTIME_ARN=...")
            print()
            print("Option 3: Export environment variables")
            print("  export COGNITO_USER_POOL_ID=...")
            print("  export COGNITO_CLIENT_ID=...")
            print("  export COGNITO_IDENTITY_POOL_ID=...")
            print("  export AGENT_RUNTIME_ARN=...")
            return 1

    except Exception as e:
        print(f"❌ Error loading configuration: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
