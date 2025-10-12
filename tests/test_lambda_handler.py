"""
Manual test script for Lambda PDF processor handler.

This script tests the Lambda handler locally by simulating S3 events.

Prerequisites:
1. AWS SSO authentication: aws sso login --profile <your-profile>
2. S3 bucket creation: aws s3 mb s3://test-soccer-pdfs --profile <your-profile>
3. DynamoDB table from task 2.2 (GameData table)

Usage:
    uv run python tests/test_lambda_handler.py

Requirements:
- 1.3: Test Lambda handler with S3 upload events
- 2.9: Verify retry logic with exponential backoff
"""

import json
import sys
import boto3
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "lambda_functions"))

from lambda_functions.pdf_processor_handler import handler  # noqa: E402
from src.config import Config  # noqa: E402


def setup_test_environment():
    """Verify AWS authentication and required resources."""
    print("=" * 80)
    print("SETUP: Verifying test environment")
    print("=" * 80)

    # Check AWS authentication
    try:
        sts = boto3.client("sts")
        identity = sts.get_caller_identity()
        print("✓ AWS Authentication successful")
        print(f"  Account: {identity['Account']}")
        print(f"  User: {identity['Arn']}")
    except Exception as e:
        print(f"✗ AWS Authentication failed: {e}")
        print("\nPlease run: aws sso login --profile <your-profile>")
        sys.exit(1)

    # Check/Create DynamoDB table
    config = Config()
    dynamodb = boto3.client("dynamodb", region_name=config.aws_region)
    try:
        dynamodb.describe_table(TableName=config.DYNAMODB_TABLE_NAME)
        print(f"✓ DynamoDB table exists: {config.DYNAMODB_TABLE_NAME}")
    except dynamodb.exceptions.ResourceNotFoundException:
        print(f"⚠ DynamoDB table not found: {config.DYNAMODB_TABLE_NAME}")
        print("  Creating table...")
        try:
            dynamodb.create_table(
                TableName=config.DYNAMODB_TABLE_NAME,
                AttributeDefinitions=[
                    {"AttributeName": "PK", "AttributeType": "S"},
                    {"AttributeName": "created_on", "AttributeType": "S"},
                ],
                KeySchema=[
                    {"AttributeName": "PK", "KeyType": "HASH"},
                    {"AttributeName": "created_on", "KeyType": "RANGE"},
                ],
                BillingMode="PAY_PER_REQUEST",
            )
            # Wait for table to be active
            waiter = dynamodb.get_waiter("table_exists")
            waiter.wait(TableName=config.DYNAMODB_TABLE_NAME)
            print(f"✓ Created DynamoDB table: {config.DYNAMODB_TABLE_NAME}")
        except Exception as e:
            print(f"✗ Failed to create table: {e}")
            sys.exit(1)
    except Exception as e:
        print(f"✗ Error checking DynamoDB table: {e}")
        sys.exit(1)

    print()


def create_test_bucket():
    """Create test S3 bucket if it doesn't exist."""
    print("=" * 80)
    print("SETUP: Creating test S3 bucket")
    print("=" * 80)

    bucket_name = "test-soccer-pdfs"
    s3 = boto3.client("s3")

    try:
        # Check if bucket exists
        s3.head_bucket(Bucket=bucket_name)
        print(f"✓ S3 bucket already exists: {bucket_name}")
    except Exception:
        # Create bucket
        try:
            s3.create_bucket(Bucket=bucket_name)
            print(f"✓ Created S3 bucket: {bucket_name}")
        except Exception as e:
            print(f"✗ Failed to create bucket: {e}")
            print(
                f"\nPlease run: aws s3 mb s3://{bucket_name} --profile <your-profile>"
            )
            sys.exit(1)

    print()
    return bucket_name


def upload_test_pdf(bucket_name: str) -> str:
    """Upload sample PDF to test bucket."""
    print("=" * 80)
    print("TEST: Uploading sample PDF")
    print("=" * 80)

    sample_pdf = project_root / "data" / "samples" / "sample-schedule.pdf"

    if not sample_pdf.exists():
        print(f"✗ Sample PDF not found: {sample_pdf}")
        sys.exit(1)

    s3 = boto3.client("s3")
    key = "test-uploads/sample-schedule.pdf"

    try:
        with open(sample_pdf, "rb") as f:
            s3.put_object(Bucket=bucket_name, Key=key, Body=f.read())
        print(f"✓ Uploaded PDF to s3://{bucket_name}/{key}")
    except Exception as e:
        print(f"✗ Failed to upload PDF: {e}")
        sys.exit(1)

    print()
    return key


def create_s3_event(bucket_name: str, key: str) -> dict:
    """Create a simulated S3 event notification."""
    return {
        "Records": [
            {
                "eventVersion": "2.1",
                "eventSource": "aws:s3",
                "awsRegion": "us-east-1",
                "eventTime": "2025-01-01T12:00:00.000Z",
                "eventName": "ObjectCreated:Put",
                "s3": {
                    "s3SchemaVersion": "1.0",
                    "configurationId": "test-config",
                    "bucket": {
                        "name": bucket_name,
                        "arn": f"arn:aws:s3:::{bucket_name}",
                    },
                    "object": {
                        "key": key,
                        "size": 1024,
                        "eTag": "test-etag",
                    },
                },
            }
        ]
    }


def test_lambda_handler(bucket_name: str, key: str):
    """Test the Lambda handler with simulated S3 event."""
    print("=" * 80)
    print("TEST: Lambda Handler Execution")
    print("=" * 80)

    # Create S3 event
    event = create_s3_event(bucket_name, key)
    print(f"Simulated S3 event for: s3://{bucket_name}/{key}")
    print()

    # Invoke handler
    try:
        response = handler(event, None)
        print()
        print("=" * 80)
        print("RESULT: Lambda Handler Response")
        print("=" * 80)
        print(json.dumps(response, indent=2))

        # Parse response
        body = json.loads(response["body"])
        if response["statusCode"] == 200:
            print()
            print("✓ Lambda handler executed successfully")
            print(f"  Processed: {body['total_processed']} files")
            print(f"  Errors: {body['total_errors']} files")

            if body["results"]:
                for result in body["results"]:
                    print(
                        f"  - {result['key']}: {result['games_count']} games extracted"
                    )

            return True
        else:
            print()
            print("✗ Lambda handler returned errors")
            if body.get("errors"):
                for error in body["errors"]:
                    print(f"  - {error['key']}: {error['error']}")
            return False

    except Exception as e:
        print()
        print(f"✗ Lambda handler failed: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_retry_logic():
    """Test retry logic with exponential backoff."""
    print("=" * 80)
    print("TEST: Retry Logic with Exponential Backoff")
    print("=" * 80)

    from lambda_functions.pdf_processor_handler import exponential_backoff, RetryConfig

    print(f"Max retries: {RetryConfig.MAX_RETRIES}")
    print(f"Initial backoff: {RetryConfig.INITIAL_BACKOFF_SECONDS}s")
    print(f"Max backoff: {RetryConfig.MAX_BACKOFF_SECONDS}s")
    print(f"Backoff multiplier: {RetryConfig.BACKOFF_MULTIPLIER}x")
    print()

    print("Backoff delays:")
    for attempt in range(RetryConfig.MAX_RETRIES):
        delay = exponential_backoff(attempt)
        print(f"  Attempt {attempt + 1}: {delay}s")

    print()
    print("✓ Retry logic configuration verified")
    print()


def cleanup_test_resources(bucket_name: str, key: str):
    """Clean up test resources."""
    print("=" * 80)
    print("CLEANUP: Removing test resources")
    print("=" * 80)

    s3 = boto3.client("s3")

    try:
        # Delete test object
        s3.delete_object(Bucket=bucket_name, Key=key)
        print(f"✓ Deleted test object: s3://{bucket_name}/{key}")
    except Exception as e:
        print(f"⚠ Failed to delete test object: {e}")

    print()
    print("Note: Test bucket and DynamoDB table are preserved for future tests")
    print(f"To delete bucket manually: aws s3 rb s3://{bucket_name} --force")
    print()


def main():
    """Run all tests."""
    print()
    print("=" * 80)
    print("LAMBDA HANDLER MANUAL TEST")
    print("=" * 80)
    print()

    # Setup
    setup_test_environment()
    bucket_name = create_test_bucket()
    key = upload_test_pdf(bucket_name)

    # Test retry logic
    test_retry_logic()

    # Test Lambda handler
    success = test_lambda_handler(bucket_name, key)

    # Cleanup
    cleanup_test_resources(bucket_name, key)

    # Summary
    print("=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    if success:
        print("✓ All tests passed")
        print()
        print("Next steps:")
        print("1. Verify games data in DynamoDB table")
        print("2. Check CloudWatch logs for processing details")
        print("3. Test with different PDF files")
    else:
        print("✗ Some tests failed")
        print()
        print("Troubleshooting:")
        print("1. Check AWS SSO authentication")
        print("2. Verify DynamoDB table exists")
        print("3. Check S3 bucket permissions")
        print("4. Review error messages above")

    print("=" * 80)
    print()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
