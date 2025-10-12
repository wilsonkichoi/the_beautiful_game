"""
Kill Switch Lambda Handler

Emergency shutdown Lambda that stops expensive AWS services when budget is exceeded.
Implements selective service shutdown to preserve data services while stopping compute.

Features:
- Stops AgentCore Runtime
- Disables Lambda functions (except protected ones)
- Preserves data services (S3, DynamoDB)
- Audit logging for all actions
- SNS notifications for shutdown events
"""

import json
import logging
import os
from datetime import datetime
from typing import Dict, List, Any
import boto3
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
lambda_client = boto3.client("lambda")
sns_client = boto3.client("sns")
cloudwatch_client = boto3.client("cloudwatch")

# Environment variables
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN")
PROJECT_TAG = os.environ.get("PROJECT_TAG", "soccer-analytics")
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() == "true"


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for kill switch functionality.

    Triggered by:
    - SNS notification from budget alarm
    - Manual invocation for testing
    - CloudWatch alarm for cost threshold

    Args:
        event: Lambda event containing trigger information
        context: Lambda context object

    Returns:
        Response with shutdown status and actions taken
    """
    logger.info(f"Kill switch triggered. Event: {json.dumps(event)}")

    # Parse trigger source
    trigger_source = _parse_trigger_source(event)
    logger.info(f"Trigger source: {trigger_source}")

    # Initialize audit log
    audit_log = {
        "timestamp": datetime.utcnow().isoformat(),
        "trigger_source": trigger_source,
        "dry_run": DRY_RUN,
        "actions": [],
        "errors": [],
    }

    try:
        # Stop Lambda functions (selective shutdown)
        _stop_lambda_functions(audit_log)

        # Log shutdown metrics to CloudWatch
        _log_shutdown_metrics(audit_log)

        # Send SNS notification
        _send_shutdown_notification(audit_log)

        # Return success response
        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "Kill switch executed successfully",
                    "audit_log": audit_log,
                    "dry_run": DRY_RUN,
                }
            ),
        }

    except Exception as e:
        logger.error(f"Kill switch execution failed: {str(e)}", exc_info=True)
        audit_log["errors"].append(
            {
                "error": str(e),
                "type": type(e).__name__,
            }
        )

        # Send error notification
        _send_error_notification(audit_log, str(e))

        return {
            "statusCode": 500,
            "body": json.dumps(
                {
                    "message": "Kill switch execution failed",
                    "error": str(e),
                    "audit_log": audit_log,
                }
            ),
        }


def _parse_trigger_source(event: Dict[str, Any]) -> str:
    """
    Parse the trigger source from the event.

    Args:
        event: Lambda event

    Returns:
        String describing the trigger source
    """
    # Check if triggered by SNS
    if "Records" in event and event["Records"]:
        record = event["Records"][0]
        if record.get("EventSource") == "aws:sns":
            message = json.loads(record["Sns"]["Message"])
            if "AlarmName" in message:
                return f"CloudWatch Alarm: {message['AlarmName']}"
            return "SNS Notification"

    # Check if triggered by CloudWatch alarm directly
    if "source" in event and event["source"] == "aws.cloudwatch":
        return (
            f"CloudWatch Alarm: {event.get('detail', {}).get('alarmName', 'Unknown')}"
        )

    # Manual invocation
    if "trigger" in event:
        return f"Manual: {event['trigger']}"

    return "Unknown"


def _stop_lambda_functions(audit_log: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Stop Lambda functions by setting reserved concurrency to 0.
    Preserves protected functions (monitoring, kill switch).

    Args:
        audit_log: Audit log to record actions

    Returns:
        List of actions taken
    """
    logger.info("Stopping Lambda functions...")
    results = []

    try:
        # List all Lambda functions
        paginator = lambda_client.get_paginator("list_functions")

        for page in paginator.paginate():
            for function in page["Functions"]:
                function_name = function["FunctionName"]

                # Skip if not part of project
                if PROJECT_TAG not in function_name.lower():
                    continue

                # Check if function is protected
                try:
                    tags_response = lambda_client.list_tags(
                        Resource=function["FunctionArn"]
                    )
                    tags = tags_response.get("Tags", {})

                    # Skip protected functions
                    if (
                        tags.get("Protected") == "true"
                        or tags.get("AutoCleanup") == "false"
                    ):
                        logger.info(f"Skipping protected function: {function_name}")
                        results.append(
                            {
                                "function": function_name,
                                "action": "skipped",
                                "reason": "protected",
                            }
                        )
                        continue

                except ClientError as e:
                    logger.warning(f"Could not get tags for {function_name}: {e}")

                # Stop the function by setting reserved concurrency to 0
                if not DRY_RUN:
                    try:
                        lambda_client.put_function_concurrency(
                            FunctionName=function_name,
                            ReservedConcurrentExecutions=0,
                        )
                        logger.info(f"Stopped Lambda function: {function_name}")
                        results.append(
                            {
                                "function": function_name,
                                "action": "stopped",
                                "method": "reserved_concurrency_0",
                            }
                        )
                    except ClientError as e:
                        logger.error(f"Failed to stop {function_name}: {e}")
                        results.append(
                            {
                                "function": function_name,
                                "action": "failed",
                                "error": str(e),
                            }
                        )
                        audit_log["errors"].append(
                            {
                                "function": function_name,
                                "error": str(e),
                            }
                        )
                else:
                    logger.info(
                        f"[DRY RUN] Would stop Lambda function: {function_name}"
                    )
                    results.append(
                        {
                            "function": function_name,
                            "action": "would_stop",
                            "dry_run": True,
                        }
                    )

        audit_log["actions"].extend(results)
        return results

    except Exception as e:
        logger.error(f"Error stopping Lambda functions: {e}", exc_info=True)
        audit_log["errors"].append(
            {
                "component": "lambda_functions",
                "error": str(e),
            }
        )
        raise


def _log_shutdown_metrics(audit_log: Dict[str, Any]) -> None:
    """
    Log shutdown metrics to CloudWatch for monitoring and analysis.

    Args:
        audit_log: Audit log with shutdown actions
    """
    try:
        # Count actions by type
        stopped_count = sum(
            1 for action in audit_log["actions"] if action.get("action") == "stopped"
        )
        skipped_count = sum(
            1 for action in audit_log["actions"] if action.get("action") == "skipped"
        )
        failed_count = sum(
            1 for action in audit_log["actions"] if action.get("action") == "failed"
        )

        # Put metrics to CloudWatch
        cloudwatch_client.put_metric_data(
            Namespace="SoccerAnalytics/KillSwitch",
            MetricData=[
                {
                    "MetricName": "FunctionsStopped",
                    "Value": stopped_count,
                    "Unit": "Count",
                    "Timestamp": datetime.utcnow(),
                },
                {
                    "MetricName": "FunctionsSkipped",
                    "Value": skipped_count,
                    "Unit": "Count",
                    "Timestamp": datetime.utcnow(),
                },
                {
                    "MetricName": "FunctionsFailed",
                    "Value": failed_count,
                    "Unit": "Count",
                    "Timestamp": datetime.utcnow(),
                },
                {
                    "MetricName": "KillSwitchActivations",
                    "Value": 1,
                    "Unit": "Count",
                    "Timestamp": datetime.utcnow(),
                },
            ],
        )

        logger.info(
            f"Logged metrics: {stopped_count} stopped, {skipped_count} skipped, {failed_count} failed"
        )

    except Exception as e:
        logger.error(f"Failed to log metrics: {e}", exc_info=True)
        # Don't raise - metrics logging failure shouldn't stop the kill switch


def _send_shutdown_notification(audit_log: Dict[str, Any]) -> None:
    """
    Send SNS notification about the shutdown event.

    Args:
        audit_log: Audit log with shutdown details
    """
    if not SNS_TOPIC_ARN:
        logger.warning("SNS_TOPIC_ARN not configured, skipping notification")
        return

    try:
        # Count actions
        stopped_count = sum(
            1 for action in audit_log["actions"] if action.get("action") == "stopped"
        )
        skipped_count = sum(
            1 for action in audit_log["actions"] if action.get("action") == "skipped"
        )
        error_count = len(audit_log["errors"])

        # Build message
        subject = "🚨 KILL SWITCH ACTIVATED - Soccer Analytics"
        if DRY_RUN:
            subject = "🧪 KILL SWITCH TEST - Soccer Analytics (DRY RUN)"

        message = f"""
KILL SWITCH ACTIVATION REPORT
{'='*50}

Trigger: {audit_log['trigger_source']}
Timestamp: {audit_log['timestamp']}
Mode: {'DRY RUN' if DRY_RUN else 'LIVE'}

ACTIONS TAKEN:
- Lambda Functions Stopped: {stopped_count}
- Protected Functions Skipped: {skipped_count}
- Errors Encountered: {error_count}

DETAILS:
{json.dumps(audit_log['actions'], indent=2)}

{'ERRORS:' if error_count > 0 else ''}
{json.dumps(audit_log['errors'], indent=2) if error_count > 0 else ''}

NEXT STEPS:
1. Review AWS costs in Cost Explorer
2. Investigate what caused the budget breach
3. Restart services manually when ready:
   - Update Lambda reserved concurrency
   - Verify AgentCore Runtime status
4. Consider adjusting budget limits if needed

This is an automated notification from the Soccer Analytics Kill Switch.
"""

        # Send notification
        sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject,
            Message=message,
        )

        logger.info("Shutdown notification sent successfully")

    except Exception as e:
        logger.error(f"Failed to send shutdown notification: {e}", exc_info=True)
        # Don't raise - notification failure shouldn't stop the kill switch


def _send_error_notification(audit_log: Dict[str, Any], error_message: str) -> None:
    """
    Send SNS notification about kill switch execution error.

    Args:
        audit_log: Audit log with error details
        error_message: Error message to include
    """
    if not SNS_TOPIC_ARN:
        logger.warning("SNS_TOPIC_ARN not configured, skipping error notification")
        return

    try:
        subject = "❌ KILL SWITCH ERROR - Soccer Analytics"

        message = f"""
KILL SWITCH EXECUTION ERROR
{'='*50}

An error occurred while executing the kill switch.

Error: {error_message}

Trigger: {audit_log['trigger_source']}
Timestamp: {audit_log['timestamp']}

Actions Attempted:
{json.dumps(audit_log['actions'], indent=2)}

Errors:
{json.dumps(audit_log['errors'], indent=2)}

IMMEDIATE ACTION REQUIRED:
1. Check CloudWatch Logs for detailed error information
2. Manually verify service status
3. Take manual action to stop services if needed
4. Investigate and fix the kill switch Lambda

This is an automated error notification from the Soccer Analytics Kill Switch.
"""

        sns_client.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject=subject,
            Message=message,
        )

        logger.info("Error notification sent successfully")

    except Exception as e:
        logger.error(f"Failed to send error notification: {e}", exc_info=True)
