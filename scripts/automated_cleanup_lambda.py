"""
AWS Lambda function for automated cleanup of old test resources.

This function is triggered by CloudWatch Events on a daily schedule
to clean up test resources older than the configured threshold.
"""

import json
import boto3
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for automated resource cleanup.

    Environment Variables:
    - CLEANUP_DAYS_OLD: Number of days after which to cleanup resources (default: 7)
    - PROJECT_NAME: Project name to filter resources (default: soccer-analytics)
    - DRY_RUN: If 'true', only log what would be deleted (default: false)
    - SNS_TOPIC_ARN: SNS topic to send notifications (optional)
    """

    # Get configuration from environment
    cleanup_days = int(os.getenv("CLEANUP_DAYS_OLD", "7"))
    project_name = os.getenv("PROJECT_NAME", "soccer-analytics")
    dry_run = os.getenv("DRY_RUN", "false").lower() == "true"
    sns_topic_arn = os.getenv("SNS_TOPIC_ARN")

    logger.info(
        f"Starting automated cleanup - Days: {cleanup_days}, Project: {project_name}, DryRun: {dry_run}"
    )

    try:
        # Initialize AWS clients
        cloudformation = boto3.client("cloudformation")
        s3 = boto3.client("s3")
        sns = boto3.client("sns") if sns_topic_arn else None

        # Find old resources
        old_resources: Dict[str, List[Dict[str, Any]]] = find_old_test_resources(
            cloudformation, s3, project_name, cleanup_days
        )

        if not old_resources["stacks"] and not old_resources["buckets"]:
            logger.info("No old test resources found to cleanup")
            return {"statusCode": 200, "body": json.dumps("No resources to cleanup")}

        # Log what will be cleaned up
        cleanup_summary = {
            "stacks_count": len(old_resources["stacks"]),
            "buckets_count": len(old_resources["buckets"]),
            "stacks": [stack["name"] for stack in old_resources["stacks"]],
            "buckets": [bucket["name"] for bucket in old_resources["buckets"]],
        }

        logger.info(f"Found resources to cleanup: {cleanup_summary}")

        # Perform cleanup
        if not dry_run:
            cleanup_results: Dict[str, List[str]] = perform_cleanup(
                cloudformation, s3, old_resources
            )
            logger.info(f"Cleanup completed: {cleanup_results}")

            # Send notification
            if sns and sns_topic_arn:
                send_cleanup_notification(
                    sns, sns_topic_arn, cleanup_summary, cleanup_results
                )
        else:
            logger.info("DRY RUN: Would have cleaned up the above resources")

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": (
                        "Cleanup completed successfully"
                        if not dry_run
                        else "Dry run completed"
                    ),
                    "resources_found": cleanup_summary,
                    "dry_run": dry_run,
                }
            ),
        }

    except Exception as e:
        logger.error(f"Error during cleanup: {str(e)}")

        # Send error notification
        if sns and sns_topic_arn:
            try:
                sns.publish(
                    TopicArn=sns_topic_arn,
                    Subject="Soccer Analytics - Cleanup Error",
                    Message=f"Automated cleanup failed with error: {str(e)}",
                )
            except Exception:
                pass  # Don't fail the function if notification fails

        return {"statusCode": 500, "body": json.dumps(f"Cleanup failed: {str(e)}")}


def find_old_test_resources(
    cloudformation: Any, s3: Any, project_name: str, days_old: int
) -> Dict[str, List[Dict[str, Any]]]:
    """Find test resources older than the specified number of days."""
    cutoff_date = datetime.now() - timedelta(days=days_old)
    old_resources: Dict[str, List[Dict[str, Any]]] = {"stacks": [], "buckets": []}

    # Find old CloudFormation stacks
    try:
        stacks = cloudformation.list_stacks(
            StackStatusFilter=["CREATE_COMPLETE", "UPDATE_COMPLETE"]
        )

        for stack in stacks["StackSummaries"]:
            stack_name = stack["StackName"]

            # Check if it's a test stack for our project
            # EXCLUDE monitoring stacks to prevent deleting SNS topic and cleanup infrastructure
            if (
                project_name in stack_name
                and "test" in stack_name
                and "monitoring" not in stack_name  # Protect monitoring infrastructure
                and stack["CreationTime"].replace(tzinfo=None) < cutoff_date
            ):

                old_resources["stacks"].append(
                    {
                        "name": stack_name,
                        "created": stack["CreationTime"],
                        "status": stack["StackStatus"],
                    }
                )

    except Exception as e:
        logger.error(f"Error finding old stacks: {str(e)}")

    # Find old S3 buckets
    try:
        buckets = s3.list_buckets()

        for bucket in buckets["Buckets"]:
            bucket_name = bucket["Name"]

            # Check if it's a test bucket for our project
            # EXCLUDE monitoring-related buckets
            if (
                project_name in bucket_name
                and "test" in bucket_name
                and "monitoring" not in bucket_name  # Protect monitoring infrastructure
                and bucket["CreationDate"].replace(tzinfo=None) < cutoff_date
            ):

                old_resources["buckets"].append(
                    {"name": bucket_name, "created": bucket["CreationDate"]}
                )

    except Exception as e:
        logger.error(f"Error finding old buckets: {str(e)}")

    return old_resources


def perform_cleanup(
    cloudformation: Any, s3: Any, old_resources: Dict[str, List[Dict[str, Any]]]
) -> Dict[str, List[str]]:
    """Perform the actual cleanup of old resources."""
    cleanup_results: Dict[str, List[str]] = {
        "deleted_stacks": [],
        "deleted_buckets": [],
        "errors": [],
    }

    # Delete CloudFormation stacks
    for stack in old_resources["stacks"]:
        try:
            logger.info(f"Deleting stack: {stack['name']}")
            cloudformation.delete_stack(StackName=stack["name"])
            cleanup_results["deleted_stacks"].append(stack["name"])
        except Exception as e:
            error_msg = f"Failed to delete stack {stack['name']}: {str(e)}"
            logger.error(error_msg)
            cleanup_results["errors"].append(error_msg)

    # Delete S3 buckets
    for bucket in old_resources["buckets"]:
        try:
            bucket_name = bucket["name"]
            logger.info(f"Deleting bucket: {bucket_name}")

            # Empty bucket first
            try:
                objects = s3.list_objects_v2(Bucket=bucket_name)
                if "Contents" in objects:
                    delete_keys = [{"Key": obj["Key"]} for obj in objects["Contents"]]
                    s3.delete_objects(
                        Bucket=bucket_name, Delete={"Objects": delete_keys}
                    )
            except Exception:
                pass  # Bucket might already be empty

            # Delete bucket
            s3.delete_bucket(Bucket=bucket_name)
            cleanup_results["deleted_buckets"].append(bucket_name)

        except Exception as e:
            error_msg = f"Failed to delete bucket {bucket['name']}: {str(e)}"
            logger.error(error_msg)
            cleanup_results["errors"].append(error_msg)

    return cleanup_results


def send_cleanup_notification(
    sns: Any,
    topic_arn: str,
    cleanup_summary: Dict[str, Any],
    cleanup_results: Dict[str, List[str]],
) -> None:
    """Send notification about cleanup results."""
    try:
        message = f"""
Soccer Analytics - Automated Cleanup Report

Resources Found:
- CloudFormation Stacks: {cleanup_summary['stacks_count']}
- S3 Buckets: {cleanup_summary['buckets_count']}

Cleanup Results:
- Deleted Stacks: {len(cleanup_results['deleted_stacks'])}
- Deleted Buckets: {len(cleanup_results['deleted_buckets'])}
- Errors: {len(cleanup_results['errors'])}

Deleted Stacks:
{chr(10).join(f"  - {stack}" for stack in cleanup_results['deleted_stacks'])}

Deleted Buckets:
{chr(10).join(f"  - {bucket}" for bucket in cleanup_results['deleted_buckets'])}

Errors:
{chr(10).join(f"  - {error}" for error in cleanup_results['errors'])}
        """

        sns.publish(
            TopicArn=topic_arn,
            Subject="Soccer Analytics - Automated Cleanup Report",
            Message=message.strip(),
        )

    except Exception as e:
        logger.error(f"Failed to send notification: {str(e)}")


# For local testing
if __name__ == "__main__":
    # Test the function locally
    test_event: Dict[str, Any] = {}
    test_context = type(
        "Context",
        (),
        {"function_name": "test-cleanup", "aws_request_id": "test-request-id"},
    )()

    result = lambda_handler(test_event, test_context)
    print(json.dumps(result, indent=2, default=str))
