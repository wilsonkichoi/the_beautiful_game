#!/usr/bin/env python3
"""
Extract agent ID from deployment ARN

Usage:
    python extract_agent_id.py <agent-arn>

Example:
    python extract_agent_id.py "arn:aws:bedrock-agentcore:us-east-1:ACCOUNT:runtime/AGENT_ID/runtime-endpoint/DEFAULT"
"""
import json
import sys
import time


def extract_agent_id(agent_arn: str) -> dict:
    """Extract agent ID and details from ARN"""

    print(f"Full ARN: {agent_arn}")
    print()

    # Extract agent ID
    if "/runtime/" not in agent_arn:
        raise ValueError(
            "Invalid ARN format. Expected format: arn:aws:bedrock-agentcore:REGION:ACCOUNT:runtime/AGENT_ID/..."
        )

    parts = agent_arn.split("/runtime/")[1].split("/")
    agent_id = parts[0]

    # Extract region from ARN
    arn_parts = agent_arn.split(":")
    region = arn_parts[3] if len(arn_parts) > 3 else "us-east-1"

    print(f"✅ Extracted Agent ID: {agent_id}")
    print(f"✅ Region: {region}")
    print()

    # Create agent details
    agent_details = {
        "agent_id": agent_id,
        "agent_name": agent_id.rsplit("-", 1)[0] if "-" in agent_id else agent_id,
        "region": region,
        "arn": agent_arn,
        "deployed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    return agent_details


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract_agent_id.py <agent-arn>")
        print("\nExample:")
        print(
            '  python extract_agent_id.py "arn:aws:bedrock-agentcore:us-east-1:ACCOUNT:runtime/AGENT_ID/runtime-endpoint/DEFAULT"'
        )
        print("\nOr paste the ARN from your deployment output")
        sys.exit(1)

    agent_arn = sys.argv[1]

    try:
        agent_details = extract_agent_id(agent_arn)

        # Save to JSON file
        with open("agent_details.json", "w") as f:
            json.dump(agent_details, f, indent=2)

        print("✅ Agent details saved to: agent_details.json")
        print("\n🎯 Test command:")
        print(f"   uv run python test_deployed_agent.py {agent_details['agent_id']}")

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
