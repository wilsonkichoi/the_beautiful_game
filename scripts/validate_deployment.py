#!/usr/bin/env python3
"""
Validate deployment after CDK deploy

Simple checks to ensure resources are accessible.
Best practice: Always validate after deployment to catch issues early.
"""

import boto3
import sys
from typing import Tuple


def validate_s3_bucket(bucket_name: str) -> Tuple[bool, str]:
    """Check if S3 bucket exists and is accessible."""
    try:
        s3 = boto3.client("s3")
        s3.head_bucket(Bucket=bucket_name)
        return True, f"✅ S3 bucket '{bucket_name}' is accessible"
    except Exception as e:
        return False, f"❌ S3 bucket error: {e}"


def validate_dynamodb_table(table_name: str) -> Tuple[bool, str]:
    """Check if DynamoDB table exists and is active."""
    try:
        dynamodb = boto3.client("dynamodb")
        response = dynamodb.describe_table(TableName=table_name)
        status = response["Table"]["TableStatus"]
        
        if status == "ACTIVE":
            return True, f"✅ DynamoDB table '{table_name}' is active"
        else:
            return False, f"⚠️  DynamoDB table '{table_name}' status: {status}"
    except Exception as e:
        return False, f"❌ DynamoDB table error: {e}"


def validate_cognito_pool(pool_id: str) -> Tuple[bool, str]:
    """Check if Cognito User Pool exists."""
    try:
        cognito = boto3.client("cognito-idp")
        cognito.describe_user_pool(UserPoolId=pool_id)
        return True, f"✅ Cognito User Pool '{pool_id}' exists"
    except Exception as e:
        return False, f"❌ Cognito User Pool error: {e}"


def validate_lambda_function(function_name: str) -> Tuple[bool, str]:
    """Check if Lambda function exists."""
    try:
        lambda_client = boto3.client("lambda")
        lambda_client.get_function(FunctionName=function_name)
        return True, f"✅ Lambda function '{function_name}' exists"
    except Exception as e:
        return False, f"❌ Lambda function error: {e}"


def main():
    """Run validation checks."""
    print("\n" + "=" * 70)
    print("🔍 VALIDATING DEPLOYMENT")
    print("=" * 70 + "\n")
    
    # Get stack name
    try:
        sts = boto3.client("sts")
        account_id = sts.get_caller_identity()["Account"]
        stack_prefix = f"soccer-analytics-{account_id[-8:]}"
    except Exception as e:
        print(f"❌ Cannot determine stack name: {e}\n")
        sys.exit(1)
    
    # Expected resource names
    bucket_name = f"{stack_prefix}-pdfs"
    games_table = f"{stack_prefix}-games"
    rate_limits_table = f"{stack_prefix}-rate-limits"
    lambda_name = f"{stack_prefix}-pdf-processor"
    
    # Try to get Cognito pool ID from CloudFormation outputs
    try:
        cfn = boto3.client("cloudformation")
        response = cfn.describe_stacks(StackName=stack_prefix)
        outputs = {
            o["OutputKey"]: o["OutputValue"]
            for o in response["Stacks"][0].get("Outputs", [])
        }
        cognito_pool_id = outputs.get("UserPoolId")
    except Exception:
        cognito_pool_id = None
    
    # Run validations
    checks = [
        validate_s3_bucket(bucket_name),
        validate_dynamodb_table(games_table),
        validate_dynamodb_table(rate_limits_table),
        validate_lambda_function(lambda_name),
    ]
    
    if cognito_pool_id:
        checks.append(validate_cognito_pool(cognito_pool_id))
    
    # Print results
    all_passed = True
    for passed, message in checks:
        print(message)
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 70)
    if all_passed:
        print("✅ ALL CHECKS PASSED")
        print("=" * 70 + "\n")
        print("🎉 Deployment is healthy!")
        print("\n💡 Next steps:")
        print("   - Deploy AgentCore: cd agentcore && uv run python deploy_agent.py")
        print("   - View resources: uv run python scripts/show_resources.py")
        print()
        sys.exit(0)
    else:
        print("❌ SOME CHECKS FAILED")
        print("=" * 70 + "\n")
        print("⚠️  Please review the errors above")
        print()
        sys.exit(1)


if __name__ == "__main__":
    main()
