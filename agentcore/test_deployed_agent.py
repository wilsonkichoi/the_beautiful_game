#!/usr/bin/env python3
"""
Test script for deployed Soccer Analytics Agent
Tests the agent after deployment to AgentCore Runtime
"""

import boto3
import json
import sys
import os


def load_agent_details():
    """Load agent details from agent_details.json if available"""
    json_path = os.path.join(os.path.dirname(__file__), "agent_details.json")
    if os.path.exists(json_path):
        with open(json_path, "r") as f:
            return json.load(f)
    return None


def test_deployed_agent(agent_id: str):
    """
    Test the deployed agent using boto3

    Args:
        agent_id: The agent ID from deployment
    """

    print("🧪 Testing Deployed Soccer Analytics Agent")
    print("=" * 50)

    # Create AgentCore client
    client = boto3.client("bedrock-agentcore", region_name="us-east-1")

    # Get the agent runtime ARN from agent_details
    agent_details = load_agent_details()
    if not agent_details or "arn" not in agent_details:
        print("❌ Error: Could not load agent ARN from agent_details.json")
        return False

    # Extract the runtime ARN (without /runtime-endpoint/DEFAULT)
    full_arn = agent_details["arn"]
    if "/runtime-endpoint/" in full_arn:
        agent_runtime_arn = full_arn.split("/runtime-endpoint/")[0]
    else:
        agent_runtime_arn = full_arn

    print(f"   Agent Runtime ARN: {agent_runtime_arn}\n")

    # Test queries
    test_queries = [
        "predict next LBFC game",
        "what are the upcoming games?",
        "analyze team performance",
    ]

    for i, query in enumerate(test_queries, 1):
        print(f"\n📝 Test {i}: {query}")
        print("-" * 50)

        try:
            # Generate a valid session ID (min 33 characters)
            import uuid

            session_id = f"test-session-{uuid.uuid4()}"

            # Prepare payload as JSON
            # The agent expects 'prompt' field based on the entrypoint definition
            payload_data = {"prompt": query, "sessionId": session_id}
            payload_bytes = json.dumps(payload_data).encode("utf-8")

            # Invoke agent runtime with correct parameters
            response = client.invoke_agent_runtime(
                agentRuntimeArn=agent_runtime_arn,
                contentType="application/json",
                accept="application/json",
                runtimeSessionId=session_id,
                payload=payload_bytes,
            )

            # Read streaming response
            if "response" in response:
                # The response is a StreamingBody object
                stream = response["response"]
                body_bytes = stream.read()
                body_text = body_bytes.decode("utf-8")

                print(
                    f"✅ Response received (Status: {response.get('statusCode', 'N/A')})"
                )
                print(f"   Session ID: {response.get('runtimeSessionId', 'N/A')}")
                print("\n📄 Agent Response:")
                print("-" * 50)

                # Try to parse as JSON, otherwise print as text
                try:
                    result = json.loads(body_text)
                    print(json.dumps(result, indent=2))
                except json.JSONDecodeError:
                    print(body_text)

                print("-" * 50)
            else:
                print("⚠️  No response body found")
                print(
                    f"Response metadata: {json.dumps(response, indent=2, default=str)}"
                )

        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback

            traceback.print_exc()
            return False

    print("\n" + "=" * 50)
    print("✅ All tests completed successfully!")
    return True


if __name__ == "__main__":
    # Try to load agent details from JSON file first
    agent_details = load_agent_details()

    # Get agent ID from command line, JSON file, or prompt
    if len(sys.argv) > 1:
        agent_id = sys.argv[1]
    elif agent_details:
        agent_id = agent_details["agent_id"]
        print("📄 Using agent details from agent_details.json")
        print(f"   Agent ID: {agent_id}")
        print()
    else:
        print("Usage: python test_deployed_agent.py <agent-id> [alias-id]")
        print("\nOr create agent_details.json with deployment details")
        print("\nTo get your agent ID, check the deployment output or run:")
        print(
            '  python -c "from bedrock_agentcore_starter_toolkit import Runtime; r = Runtime(); print(r.status())"'
        )
        sys.exit(1)

    try:
        success = test_deployed_agent(agent_id)
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Test error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
