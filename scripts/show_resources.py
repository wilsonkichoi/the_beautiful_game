#!/usr/bin/env python3
"""
Show deployed resources for Soccer Analytics AI Agent

Simple script to display what's currently deployed in AWS.
Best practice: Always know what resources are running to manage costs.
"""

import boto3
import json
import sys
from typing import Dict, Optional


def get_stack_name() -> Optional[str]:
    """Get the deployed stack name."""
    try:
        sts = boto3.client("sts")
        account_id = sts.get_caller_identity()["Account"]
        return f"soccer-analytics-{account_id[-8:]}"
    except Exception as e:
        print(f"❌ Error getting account ID: {e}")
        return None


def get_stack_outputs(stack_name: str) -> Dict:
    """Get CloudFormation stack outputs."""
    try:
        cfn = boto3.client("cloudformation")
        response = cfn.describe_stacks(StackName=stack_name)
        
        if not response["Stacks"]:
            return {}
        
        stack = response["Stacks"][0]
        outputs = {}
        
        for output in stack.get("Outputs", []):
            outputs[output["OutputKey"]] = output["OutputValue"]
        
        return outputs
    except cfn.exceptions.ClientError:
        return {}


def check_agentcore_deployment() -> Optional[Dict]:
    """Check if AgentCore is deployed."""
    try:
        ecs = boto3.client("ecs")
        
        # List clusters
        clusters = ecs.list_clusters()
        
        for cluster_arn in clusters.get("clusterArns", []):
            if "soccer-analytics" in cluster_arn:
                # Get services in this cluster
                services = ecs.list_services(cluster=cluster_arn)
                
                if services.get("serviceArns"):
                    service_arn = services["serviceArns"][0]
                    service_details = ecs.describe_services(
                        cluster=cluster_arn, services=[service_arn]
                    )
                    
                    if service_details.get("services"):
                        service = service_details["services"][0]
                        return {
                            "cluster": cluster_arn.split("/")[-1],
                            "service": service["serviceName"],
                            "status": service["status"],
                            "running_count": service["runningCount"],
                            "desired_count": service["desiredCount"],
                        }
        
        return None
    except Exception:
        return None


def main():
    """Display all deployed resources."""
    print("\n" + "=" * 70)
    print("📦 SOCCER ANALYTICS - DEPLOYED RESOURCES")
    print("=" * 70 + "\n")
    
    # Get stack name
    stack_name = get_stack_name()
    if not stack_name:
        print("❌ Cannot determine stack name\n")
        sys.exit(1)
    
    print(f"🏷️  Stack Name: {stack_name}\n")
    
    # Get stack outputs
    outputs = get_stack_outputs(stack_name)
    
    if not outputs:
        print("❌ Stack not deployed or no outputs found")
        print("\n💡 Deploy with: cdk deploy --outputs-file cdk-outputs.json\n")
        sys.exit(1)
    
    # Display CDK resources
    print("📋 CDK Resources:")
    print(f"   S3 Bucket:      {outputs.get('PdfBucketName', 'Not found')}")
    print(f"   DynamoDB Table: {outputs.get('GamesTableName', 'Not found')}")
    print(f"   Cognito Pool:   {outputs.get('UserPoolId', 'Not found')}")
    print(f"   Identity Pool:  {outputs.get('IdentityPoolId', 'Not found')}")
    
    # Check Lambda
    try:
        lambda_client = boto3.client("lambda")
        functions = lambda_client.list_functions()
        
        pdf_processor = None
        for func in functions["Functions"]:
            if "pdf-processor" in func["FunctionName"]:
                pdf_processor = func["FunctionName"]
                break
        
        if pdf_processor:
            print(f"   Lambda:         {pdf_processor}")
        else:
            print("   Lambda:         Not found")
    except Exception:
        print("   Lambda:         Error checking")
    
    # Check AgentCore
    print("\n🤖 AgentCore Runtime:")
    agentcore = check_agentcore_deployment()
    
    if agentcore:
        print(f"   Cluster:  {agentcore['cluster']}")
        print(f"   Service:  {agentcore['service']}")
        print(f"   Status:   {agentcore['status']}")
        print(f"   Tasks:    {agentcore['running_count']}/{agentcore['desired_count']}")
    else:
        print("   Status:   Not deployed")
        print("\n   💡 Deploy with:")
        print("      cd agentcore && uv run python deploy_agent.py")
    
    # Summary
    print("\n" + "=" * 70)
    print("✅ Resource check complete")
    print("=" * 70 + "\n")
    
    # Cost reminder
    print("💰 Cost Management:")
    print("   - Pause resources: uv run python scripts/pause_resources.py --all")
    print("   - Resume resources: uv run python scripts/resume_resources.py --all")
    print("   - Cleanup all:     scripts/cleanup_all.sh")
    print()


if __name__ == "__main__":
    main()
