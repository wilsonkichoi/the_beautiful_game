#!/usr/bin/env python3
"""
Deployment script for Soccer Analytics Agent to AgentCore Runtime
Based on: https://aws.github.io/bedrock-agentcore-starter-toolkit/user-guide/runtime/quickstart.html
"""

import time
import os
import boto3
from bedrock_agentcore_starter_toolkit import Runtime
from boto3.session import Session


def update_iam_permissions():
    """
    Update IAM permissions for AgentCore Runtime execution role.
    Adds DynamoDB and Bedrock permissions automatically during deployment.
    """
    import json
    import yaml

    try:
        print("   🔍 Looking for execution role...")

        # Load bedrock_agentcore.yaml to get execution role
        config_path = os.path.join(os.path.dirname(__file__), ".bedrock_agentcore.yaml")
        if not os.path.exists(config_path):
            print(
                "   ⚠️  .bedrock_agentcore.yaml not found yet (will be created during deployment)"
            )
            return False

        with open(config_path, "r") as f:
            bedrock_config = yaml.safe_load(f)

        default_agent = bedrock_config.get("default_agent")
        if not default_agent:
            print("   ⚠️  No default agent found in configuration")
            return False

        agent_config = bedrock_config.get("agents", {}).get(default_agent, {})
        execution_role_arn = agent_config.get("aws", {}).get("execution_role")

        if not execution_role_arn:
            print("   ⚠️  Could not find execution role ARN")
            return False

        # Extract role name from ARN
        role_name = execution_role_arn.split("/")[-1]
        print(f"   ✅ Found execution role: {role_name}")

        # Get AWS account and region
        sts = boto3.client("sts")
        identity = sts.get_caller_identity()
        account_id = identity["Account"]

        session = Session()
        region = session.region_name or "us-east-1"

        # Load table names from CDK outputs
        games_table_name = "GameData"  # Default fallback
        rate_limits_table_name = "RateLimits"  # Default fallback

        cdk_outputs_path = os.path.join(
            os.path.dirname(__file__), "..", "cdk-outputs.json"
        )
        if os.path.exists(cdk_outputs_path):
            try:
                with open(cdk_outputs_path, "r") as f:
                    cdk_outputs = json.load(f)

                # Find table names from CDK outputs
                for stack_name, outputs in cdk_outputs.items():
                    if "GamesTableName" in outputs:
                        games_table_name = outputs["GamesTableName"]
                        print(f"   📋 Using games table from CDK: {games_table_name}")
                    if "RateLimitsTableName" in outputs:
                        rate_limits_table_name = outputs["RateLimitsTableName"]
                        print(
                            f"   📋 Using rate limits table from CDK: {rate_limits_table_name}"
                        )
            except Exception as e:
                print(f"   ⚠️  Could not read CDK outputs: {e}")
                print("   💡 Using default table names")
        else:
            print("   ⚠️  CDK outputs not found, using default table names")

        # Create inline policy with required permissions
        policy_name = "AgentCoreRuntimePermissions"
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
                        f"arn:aws:dynamodb:{region}:{account_id}:table/{games_table_name}",
                        f"arn:aws:dynamodb:{region}:{account_id}:table/{games_table_name}/index/*",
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
                        f"arn:aws:dynamodb:{region}:{account_id}:table/{rate_limits_table_name}",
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

        # Attach the inline policy
        iam = boto3.client("iam")
        iam.put_role_policy(
            RoleName=role_name,
            PolicyName=policy_name,
            PolicyDocument=json.dumps(policy_document),
        )

        print("   ✅ Added IAM permissions:")
        print(f"      - DynamoDB: {games_table_name} table")
        print(f"      - DynamoDB: {rate_limits_table_name} table (with TTL)")
        print("      - Bedrock: Claude Sonnet 4.5 models")
        return True

    except Exception as e:
        print(f"   ⚠️  Could not update IAM permissions: {e}")
        print(
            "   💡 You can manually run: uv run python agentcore/update_iam_permissions.py"
        )
        return False


def deploy_agent():
    """Deploy the soccer analytics agent to AgentCore Runtime"""

    print("🚀 Deploying Soccer Analytics Agent to AgentCore Runtime")
    print("=" * 60)

    # Copy source files to agentcore/src directory for deployment
    import shutil
    import os

    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    src_source = os.path.join(parent_dir, "src")
    src_dest = os.path.join(script_dir, "src")

    print("\n📦 Preparing source files...")
    if os.path.exists(src_source):
        # Remove old src dest directory if it exists
        if os.path.exists(src_dest):
            shutil.rmtree(src_dest)
        # Copy src source directory to src dest
        shutil.copytree(src_source, src_dest)
        print(f"   ✅ Copied {src_source} -> {src_dest}")
    else:
        print(f"   ⚠️  Warning: {src_source} not found")
    
    # Create runtime config with table names from CDK outputs
    print("\n📝 Creating runtime configuration...")
    runtime_config = {}
    cdk_outputs_path = os.path.join(parent_dir, "cdk-outputs.json")
    if os.path.exists(cdk_outputs_path):
        try:
            import json
            with open(cdk_outputs_path, "r") as f:
                cdk_outputs = json.load(f)
            
            # Find table names from CDK outputs
            for stack_name, outputs in cdk_outputs.items():
                if "RateLimitsTableName" in outputs:
                    runtime_config["rate_limits_table_name"] = outputs["RateLimitsTableName"]
                    print(f"   ✅ Rate limits table: {outputs['RateLimitsTableName']}")
                if "GamesTableName" in outputs:
                    runtime_config["games_table_name"] = outputs["GamesTableName"]
                    print(f"   ✅ Games table: {outputs['GamesTableName']}")
            
            # Write runtime config
            runtime_config_path = os.path.join(script_dir, "runtime_config.json")
            with open(runtime_config_path, "w") as f:
                json.dump(runtime_config, f, indent=2)
            print(f"   ✅ Created runtime_config.json")
        except Exception as e:
            print(f"   ⚠️  Could not create runtime config: {e}")
    else:
        print(f"   ⚠️  CDK outputs not found, using default table names")

    # Get AWS session and region
    boto_session = Session()
    region = boto_session.region_name or "us-east-1"

    print(f"\n📍 Region: {region}")

    # Initialize Runtime
    agentcore_runtime = Runtime()

    # Agent configuration
    agent_name = "soccer_analytics_agent"

    print(f"\n⚙️  Configuring agent: {agent_name}")

    # Configure the agent
    # Use existing execution role (if you don't have IAM permissions)
    # Replace with your actual execution role ARN from AWS admin
    execution_role_arn = None  # e.g., "arn:aws:iam::123456789012:role/YourRoleName"

    if execution_role_arn:
        agentcore_runtime.configure(
            entrypoint="app.py",
            execution_role_arn=execution_role_arn,
            auto_create_ecr=True,
            requirements_file="requirements.txt",
            region=region,
            agent_name=agent_name,
        )
    else:
        # Try auto-create (requires IAM permissions)
        agentcore_runtime.configure(
            entrypoint="app.py",
            auto_create_execution_role=True,
            auto_create_ecr=True,
            requirements_file="requirements.txt",
            region=region,
            agent_name=agent_name,
        )

    print("\n✅ Configuration complete:")
    print("   - Entrypoint: app.py")
    print("   - Requirements: requirements.txt")
    print("   - Execution role: Auto-created")
    print("   - ECR repository: Auto-created")

    # Launch the agent
    print("\n🚀 Launching agent to AgentCore Runtime...")
    agentcore_runtime.launch()

    print("\n✅ Launch initiated")

    # Wait for deployment to complete
    print("\n⏳ Waiting for deployment to complete...")

    status_response = agentcore_runtime.status()
    status = status_response.endpoint["status"]
    end_status = ["READY", "CREATE_FAILED", "DELETE_FAILED", "UPDATE_FAILED"]

    while status not in end_status:
        print(f"   Status: {status}")
        time.sleep(10)
        status_response = agentcore_runtime.status()
        status = status_response.endpoint["status"]

    if status == "READY":
        print("\n✅ Deployment successful!")

        # Update IAM permissions now that the role exists
        print("\n🔐 Updating IAM permissions...")
        update_iam_permissions()

        print("\n📋 Agent Details:")
        print(f"   - Name: {agent_name}")
        print(f"   - Status: {status}")
        print(f"   - Region: {region}")

        # Extract agent ID and alias ID from response
        endpoint = status_response.endpoint
        agent_id = status_response.agent.get('agentRuntimeId')
        agent_arn = status_response.agent.get('agentRuntimeArn')

        # Print invocation details
        if agent_id:
            print(f"   - Agent ID: {agent_id}")

        print("\n🎯 Invocation Details:")
        if agent_id:
            print(f"   Agent ID: {agent_id}")
            print("\n   Test command:")
            print(f"   uv run python test_deployed_agent.py {agent_id}")
        else:
            print("   ⚠️  Could not extract agent ID from response")
            print("   Check the endpoint details above")

        # Save agent details to file for easy reference
        # Always save if we have agent_id or agent_arn
        if agent_id or agent_arn:
            import json

            agent_details = {
                "agent_id": agent_id,
                "agent_name": agent_name,
                "region": region,
                "arn": agent_arn,
                "deployed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "endpoint_arn": endpoint.get('agentRuntimeEndpointArn'), 
                "endpoint_id": endpoint.get('id'), 
            }

            with open("agent_details.json", "w") as f:
                json.dump(agent_details, f, indent=2)

            print("\n💾 Agent details saved to: agent_details.json")

        print("\n🎯 Next Steps:")
        print("   1. Test the agent:")
        if agent_id:
            print(f"      uv run python test_deployed_agent.py {agent_id}")
        else:
            print("      uv run python test_deployed_agent.py <agent-id>")
        print("   2. Integrate with Streamlit UI (task 9)")

        # Cleanup: Remove copied src directory
        print("\n🧹 Cleaning up...")
        if os.path.exists(src_dest):
            shutil.rmtree(src_dest)
            print(f"   ✅ Removed temporary src directory: {src_dest}")

        return True
    else:
        print(f"\n❌ Deployment failed with status: {status}")
        
        # Cleanup: Remove copied src directory even on failure
        print("\n🧹 Cleaning up...")
        if os.path.exists(src_dest):
            shutil.rmtree(src_dest)
            print(f"   ✅ Removed temporary src directory: {src_dest}")
        
        return False


if __name__ == "__main__":
    import sys

    try:
        success = deploy_agent()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Deployment error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
