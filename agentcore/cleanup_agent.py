#!/usr/bin/env python3
"""
Cleanup script for Soccer Analytics AgentCore Runtime

This script removes ONLY the AgentCore runtime and its associated resources.
It does NOT delete CDK-managed resources (Lambda, DynamoDB, S3, etc.)

Usage:
    cd agentcore
    uv run python cleanup_agent.py
"""

import boto3
import os
import yaml
from boto3.session import Session
from bedrock_agentcore_starter_toolkit import Runtime


def cleanup_agentcore_only():
    """Clean up ONLY the AgentCore runtime - not CDK resources"""

    print("🧹 Cleaning up Soccer Analytics AgentCore Runtime")
    print("=" * 60)
    print("\n⚠️  This will delete:")
    print("   - AgentCore Runtime endpoint")
    print("   - AgentCore ECR repository")
    print("   - AgentCore CloudWatch logs")
    print("")
    print("✅ This will NOT delete:")
    print("   - Lambda functions (managed by CDK)")
    print("   - DynamoDB tables (managed by CDK)")
    print("   - S3 buckets (managed by CDK)")
    print("   - IAM roles (managed by CDK)")
    print("")

    # Confirm deletion
    response = input("Are you sure you want to continue? (yes/no): ")
    if response.lower() not in ["yes", "y"]:
        print("\n❌ Cleanup cancelled")
        return False

    # Get AWS session and region
    boto_session = Session()
    region = boto_session.region_name or "us-east-1"

    print(f"\n📍 Region: {region}")
    print("\n🗑️  Starting cleanup...")

    try:
        # Initialize AWS clients
        ecr_client = boto3.client("ecr", region_name=region)
        logs_client = boto3.client("logs", region_name=region)

        # 1. Delete AgentCore Runtime using bedrock-agentcore-control API
        print("\n1️⃣  Deleting AgentCore Runtime...")
        try:
            agentcore_control = boto3.client("bedrock-agentcore-control", region_name=region)
            
            # List all agent runtimes
            runtimes = agentcore_control.list_agent_runtimes()
            deleted_count = 0
            
            for runtime in runtimes.get("agentRuntimes", []):
                runtime_id = runtime.get("agentRuntimeId", "")
                runtime_name = runtime.get("agentRuntimeName", "unknown")
                
                # Only delete our soccer analytics runtime
                if "soccer" in runtime_name.lower():
                    print(f"   Found runtime: {runtime_name} ({runtime_id})")
                    print(f"   Deleting runtime...")
                    response = agentcore_control.delete_agent_runtime(
                        agentRuntimeId=runtime_id
                    )
                    deleted_count += 1
                    print(f"   ✅ Runtime deleted: {response.get('status', 'deleted')}")
            
            if deleted_count == 0:
                print("   ℹ️  No soccer analytics runtimes found (may already be deleted)")
            
        except Exception as e:
            print(f"   ⚠️  Error deleting AgentCore runtime: {e}")
            print(f"   ℹ️  This is normal if the runtime was already deleted or never deployed")

        # 2. Delete AgentCore ECR repository (not CDK-managed ones)
        print("\n2️⃣  Deleting AgentCore ECR repository...")
        try:
            repositories = ecr_client.describe_repositories()
            deleted_count = 0
            for repo in repositories.get("repositories", []):
                repo_name = repo["repositoryName"]

                # Only delete AgentCore-specific ECR repositories
                if "bedrock-agentcore" in repo_name.lower() and "soccer" in repo_name.lower():
                    print(f"   Deleting repository: {repo_name}")
                    ecr_client.delete_repository(repositoryName=repo_name, force=True)
                    deleted_count += 1
                    print(f"   ✅ Repository deleted: {repo_name}")

            if deleted_count == 0:
                print("   ℹ️  No AgentCore ECR repositories found")
            else:
                print(f"   ✅ Deleted {deleted_count} repository(ies)")
        except Exception as e:
            print(f"   ⚠️  Error deleting ECR repositories: {e}")

        # 3. Delete AgentCore CloudWatch log groups only
        print("\n3️⃣  Deleting AgentCore CloudWatch log groups...")
        try:
            log_groups = logs_client.describe_log_groups()
            deleted_count = 0

            for log_group in log_groups.get("logGroups", []):
                log_group_name = log_group["logGroupName"]

                # Only delete AgentCore-specific log groups (not Lambda/ECS logs)
                if "/aws/bedrock-agentcore" in log_group_name.lower():
                    print(f"   Deleting log group: {log_group_name}")
                    logs_client.delete_log_group(logGroupName=log_group_name)
                    deleted_count += 1
                    print(f"   ✅ Log group deleted: {log_group_name}")

            if deleted_count == 0:
                print("   ℹ️  No AgentCore log groups found")
            else:
                print(f"   ✅ Deleted {deleted_count} log group(s)")
        except Exception as e:
            print(f"   ⚠️  Error deleting log groups: {e}")

        print("\n" + "=" * 60)
        print("✅ AgentCore cleanup completed!")
        print("\nResources cleaned up:")
        print("   ✅ AgentCore Runtime endpoint")
        print("   ✅ AgentCore ECR repository")
        print("   ✅ AgentCore CloudWatch log groups")
        print("\n💡 CDK-managed resources (Lambda, DynamoDB, S3) were NOT deleted")

        return True

    except Exception as e:
        print(f"\n❌ Cleanup error: {e}")
        import traceback
        traceback.print_exc()

        print("\n💡 Manual cleanup instructions:")
        print("\n1. Delete AgentCore runtime:")
        print("   cd agentcore && uv run python -c \"from bedrock_agentcore_starter_toolkit import Runtime; Runtime().delete(agent_name='soccer_analytics_agent')\"")
        print("\n2. Delete ECR repository:")
        print("   aws ecr delete-repository --repository-name bedrock-agentcore-soccer_analytics_agent --force --region us-east-1")
        print("\n3. Delete CloudWatch log groups:")
        print("   aws logs delete-log-group --log-group-name /aws/bedrock-agentcore/runtimes/soccer_analytics_agent-<id>-DEFAULT --region us-east-1")

        return False


if __name__ == "__main__":
    cleanup_agentcore_only()
