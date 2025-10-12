#!/usr/bin/env python3
"""
CDK App for Soccer Analytics AI Agent
"""

import os
import boto3
from aws_cdk import App, Environment

from stacks.soccer_analytics_stack import SoccerAnalyticsStack


def get_environment() -> Environment:
    """Get CDK environment from environment variables or AWS CLI."""
    account = os.getenv("CDK_DEFAULT_ACCOUNT")
    region = os.getenv("CDK_DEFAULT_REGION", "us-east-1")

    if not account:
        # Get from AWS CLI
        try:
            sts = boto3.client("sts")
            account = sts.get_caller_identity()["Account"]
        except Exception as e:
            raise ValueError(
                f"CDK_DEFAULT_ACCOUNT not set and cannot determine from AWS CLI: {e}"
            )

    return Environment(account=account, region=region)


def get_stack_name_prefix() -> str:
    """Get stack name prefix using last 8 digits of account ID (task 10.1)."""
    try:
        sts = boto3.client("sts")
        account_id = sts.get_caller_identity()["Account"]
        return f"soccer-analytics-{account_id[-8:]}"
    except Exception as e:
        raise ValueError(f"Cannot determine AWS account ID: {e}")


app = App()

# Get configuration
env = get_environment()
stack_prefix = get_stack_name_prefix()

# Print deployment info
print("\n" + "=" * 80)
print("🚀 SOCCER ANALYTICS AI AGENT DEPLOYMENT")
print("=" * 80)
print(f"📦 Stack Name: {stack_prefix}")
print(f"🌍 Region: {env.region}")
print(f"🔢 Account: {env.account}")
print("")
print("💰 Estimated Monthly Costs (POC):")
print("   - Lambda Functions: $5.00 - $20.00")
print("   - AgentCore Runtime: $10.00 - $50.00 (when deployed)")
print("   - S3 Storage: $0.50 - $2.00")
print("   - DynamoDB: $1.00 - $5.00")
print("   - Cognito: $0.00 (free tier)")
print("   - CloudWatch: $1.00 - $3.00")
print("   - Total Estimate: $17.50 - $80.00/month")
print("=" * 80 + "\n")

# Create main application stack (single stack for POC)
main_stack = SoccerAnalyticsStack(
    app,
    stack_prefix,
    env=env,
    description="Soccer Analytics AI Agent - POC Infrastructure",
)

print(f"✅ Stack configured: {stack_prefix}")
print(f"📝 Deploy with: cdk deploy\n")

app.synth()
