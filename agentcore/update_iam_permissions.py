#!/usr/bin/env python3
"""
Update IAM permissions for AgentCore Runtime execution role
Adds DynamoDB and Bedrock permissions
"""

import boto3
import json
import os


def get_agent_config():
    """Load agent configuration from agent_details.json"""
    import json

    config_path = os.path.join(os.path.dirname(__file__), "agent_details.json")
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            return json.load(f)
    return None


def update_execution_role_permissions(
    game_data_table="GameData", rate_limits_table="RateLimits"
):
    """Add DynamoDB and Bedrock permissions to the execution role"""

    # Get AWS account and region dynamically
    sts = boto3.client("sts")
    identity = sts.get_caller_identity()
    account_id = identity["Account"]

    session = boto3.Session()
    region = session.region_name or "us-east-1"

    # Get role name from bedrock_agentcore.yaml
    import yaml

    config_path = os.path.join(os.path.dirname(__file__), ".bedrock_agentcore.yaml")
    if not os.path.exists(config_path):
        print("❌ Error: .bedrock_agentcore.yaml not found. Deploy the agent first.")
        return False

    with open(config_path, "r") as f:
        bedrock_config = yaml.safe_load(f)

    # Extract execution role ARN from config
    default_agent = bedrock_config.get("default_agent")
    if not default_agent:
        print("❌ Error: No default agent found in configuration")
        return False

    agent_config = bedrock_config.get("agents", {}).get(default_agent, {})
    execution_role_arn = agent_config.get("aws", {}).get("execution_role")

    if not execution_role_arn:
        print("❌ Error: Could not find execution role ARN in configuration")
        return False

    # Extract role name from ARN: arn:aws:iam::ACCOUNT:role/ROLE_NAME
    role_name = execution_role_arn.split("/")[-1]
    print(f"📋 Found execution role: {role_name}")

    iam = boto3.client("iam")
    policy_name = "AdditionalAgentPermissions"

    # Additional permissions needed by the agent
    policy_document = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "DynamoDBGameDataAccess",
                "Effect": "Allow",
                "Action": [
                    "dynamodb:GetItem",
                    "dynamodb:PutItem",
                    "dynamodb:Query",
                    "dynamodb:Scan",
                    "dynamodb:UpdateItem",
                    "dynamodb:DeleteItem",
                    "dynamodb:DescribeTable",
                ],
                "Resource": [
                    f"arn:aws:dynamodb:{region}:{account_id}:table/{game_data_table}",
                    f"arn:aws:dynamodb:{region}:{account_id}:table/{game_data_table}/index/*",
                ],
            },
            {
                "Sid": "DynamoDBRateLimitsAccess",
                "Effect": "Allow",
                "Action": [
                    "dynamodb:GetItem",
                    "dynamodb:PutItem",
                    "dynamodb:Query",
                    "dynamodb:Scan",
                    "dynamodb:UpdateItem",
                    "dynamodb:DeleteItem",
                    "dynamodb:DescribeTable",
                    "dynamodb:UpdateTimeToLive",
                ],
                "Resource": [
                    f"arn:aws:dynamodb:{region}:{account_id}:table/{rate_limits_table}",
                ],
            },
            {
                "Sid": "BedrockModelAccess",
                "Effect": "Allow",
                "Action": [
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                ],
                "Resource": [
                    f"arn:aws:bedrock:{region}::foundation-model/us.anthropic.claude-sonnet-4-5-*",
                    f"arn:aws:bedrock:{region}::foundation-model/anthropic.claude-*",
                ],
            },
        ],
    }

    print(f"🔧 Updating IAM role: {role_name}")
    print(f"   Region: {region}")
    print(f"   Account: {account_id}")
    print(f"   Adding policy: {policy_name}")

    try:
        # Put the inline policy
        iam.put_role_policy(
            RoleName=role_name,
            PolicyName=policy_name,
            PolicyDocument=json.dumps(policy_document),
        )

        print("\n✅ Successfully added permissions:")
        print(f"   - DynamoDB: {game_data_table} table access")
        print(f"   - DynamoDB: {rate_limits_table} table access (with TTL)")
        print("   - Bedrock: Claude Sonnet 4.5 model access")
        print("\n💡 The agent can now:")
        print(f"   - Read/write to DynamoDB table: {game_data_table}")
        print(f"   - Read/write to DynamoDB table: {rate_limits_table}")
        print("   - Invoke Bedrock Claude models")

        return True

    except Exception as e:
        print(f"\n❌ Error updating IAM role: {e}")
        return False


if __name__ == "__main__":
    import sys

    try:
        success = update_execution_role_permissions()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
