#!/usr/bin/env python3
"""
Simple test to verify AgentCore SDK and agent work correctly
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

print("🧪 Simple AgentCore Test")
print("=" * 50)

# Test 1: Import bedrock-agentcore
print("\n1️⃣  Testing bedrock-agentcore import...")
try:
    from bedrock_agentcore import BedrockAgentCoreApp
    print("   ✅ bedrock-agentcore imported successfully")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 2: Import starter toolkit
print("\n2️⃣  Testing bedrock-agentcore-starter-toolkit import...")
try:
    from bedrock_agentcore_starter_toolkit import Runtime
    print("   ✅ bedrock-agentcore-starter-toolkit imported successfully")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 3: Import SoccerAnalyticsAgent
print("\n3️⃣  Testing SoccerAnalyticsAgent import...")
try:
    from soccer_agent import SoccerAnalyticsAgent, create_agent
    from config import Config
    print("   ✅ SoccerAnalyticsAgent imported successfully")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 4: Create agent
print("\n4️⃣  Testing agent creation...")
try:
    agent = create_agent()
    print(f"   ✅ Agent created with {agent.llm_provider} LLM")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 5: Test BedrockAgentCoreApp
print("\n5️⃣  Testing BedrockAgentCoreApp...")
try:
    app = BedrockAgentCoreApp()
    print("   ✅ BedrockAgentCoreApp created successfully")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

print("\n" + "=" * 50)
print("✅ All tests passed!")
print("\n💡 Next steps:")
print("   1. Deploy to AWS: uv run python agentcore/deploy_agent.py")
print("   2. Test deployed agent: uv run python agentcore/test_deployed_agent.py <agent-id>")
print("   3. Cleanup: uv run python agentcore/cleanup_agent.py")
