"""
Recovery Script for Kill Switch Activation

This script helps recover services after the kill switch has been activated.
It restores Lambda function concurrency and verifies service status.

Usage:
    # Dry run to see what would be restored
    uv run python scripts/recover_from_kill_switch.py --dry-run

    # Actually restore services
    uv run python scripts/recover_from_kill_switch.py

    # Restore specific function
    uv run python scripts/recover_from_kill_switch.py --function <function-name>

Prerequisites:
    - AWS SSO authentication: aws sso login --profile <your-profile>
    - Appropriate IAM permissions to modify Lambda functions
"""

import argparse
import sys
import boto3
from botocore.exceptions import ClientError
from typing import List, Dict, Any


def list_stopped_functions(
    project_tag: str = "soccer-analytics",
) -> List[Dict[str, Any]]:
    """
    List all Lambda functions that have been stopped (reserved concurrency = 0).

    Args:
        project_tag: Project tag to filter functions

    Returns:
        List of stopped function details
    """
    lambda_client = boto3.client("lambda")
    stopped_functions = []

    print("🔍 Searching for stopped Lambda functions...")

    try:
        paginator = lambda_client.get_paginator("list_functions")

        for page in paginator.paginate():
            for function in page["Functions"]:
                function_name = function["FunctionName"]

                # Skip if not part of project
                if project_tag not in function_name.lower():
                    continue

                # Check if function has reserved concurrency set to 0
                try:
                    concurrency_response = lambda_client.get_function_concurrency(
                        FunctionName=function_name
                    )

                    reserved_concurrency = concurrency_response.get(
                        "ReservedConcurrentExecutions"
                    )

                    if reserved_concurrency == 0:
                        # Get function tags
                        tags_response = lambda_client.list_tags(
                            Resource=function["FunctionArn"]
                        )
                        tags = tags_response.get("Tags", {})

                        stopped_functions.append(
                            {
                                "name": function_name,
                                "arn": function["FunctionArn"],
                                "runtime": function["Runtime"],
                                "tags": tags,
                                "protected": tags.get("Protected") == "true",
                            }
                        )

                except ClientError as e:
                    if e.response["Error"]["Code"] != "ResourceNotFoundException":
                        print(
                            f"⚠️  Could not check concurrency for {function_name}: {e}"
                        )

        return stopped_functions

    except ClientError as e:
        print(f"❌ Error listing Lambda functions: {e}")
        sys.exit(1)


def restore_function(function_name: str, dry_run: bool = False) -> bool:
    """
    Restore a Lambda function by removing the reserved concurrency limit.

    Args:
        function_name: Name of the function to restore
        dry_run: If True, only simulate the restoration

    Returns:
        True if successful, False otherwise
    """
    lambda_client = boto3.client("lambda")

    try:
        if not dry_run:
            lambda_client.delete_function_concurrency(FunctionName=function_name)
            print(f"   ✅ Restored: {function_name}")
        else:
            print(f"   [DRY RUN] Would restore: {function_name}")

        return True

    except ClientError as e:
        print(f"   ❌ Failed to restore {function_name}: {e}")
        return False


def verify_function_status(function_name: str) -> Dict[str, Any]:
    """
    Verify the status of a Lambda function after restoration.

    Args:
        function_name: Name of the function to verify

    Returns:
        Dictionary with function status details
    """
    lambda_client = boto3.client("lambda")

    try:
        # Get function configuration
        config = lambda_client.get_function_configuration(FunctionName=function_name)

        # Get concurrency settings
        try:
            concurrency = lambda_client.get_function_concurrency(
                FunctionName=function_name
            )
            reserved_concurrency = concurrency.get("ReservedConcurrentExecutions")
        except ClientError:
            reserved_concurrency = None

        return {
            "name": function_name,
            "state": config.get("State"),
            "last_update_status": config.get("LastUpdateStatus"),
            "reserved_concurrency": reserved_concurrency,
            "healthy": config.get("State") == "Active" and reserved_concurrency != 0,
        }

    except ClientError as e:
        return {
            "name": function_name,
            "error": str(e),
            "healthy": False,
        }


def main():
    """Main entry point for the recovery script."""
    parser = argparse.ArgumentParser(
        description="Recover services after kill switch activation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry run to see what would be restored
  uv run python scripts/recover_from_kill_switch.py --dry-run

  # Actually restore all stopped functions
  uv run python scripts/recover_from_kill_switch.py

  # Restore specific function
  uv run python scripts/recover_from_kill_switch.py --function my-function

Prerequisites:
  - AWS SSO authentication: aws sso login --profile <your-profile>
  - IAM permissions: lambda:DeleteFunctionConcurrency, lambda:GetFunction
        """,
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be restored without actually doing it",
    )

    parser.add_argument(
        "--function",
        type=str,
        help="Restore a specific function by name",
    )

    parser.add_argument(
        "--project-tag",
        type=str,
        default="soccer-analytics",
        help="Project tag to filter functions (default: soccer-analytics)",
    )

    parser.add_argument(
        "--skip-protected",
        action="store_true",
        help="Skip functions tagged as Protected",
    )

    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip confirmation prompt and proceed automatically",
    )

    args = parser.parse_args()

    print("🔧 Kill Switch Recovery Tool")
    print("=" * 50)

    if args.dry_run:
        print("⚠️  Running in DRY RUN mode - no changes will be made")

    # If specific function provided, restore it
    if args.function:
        print(f"\n📦 Restoring specific function: {args.function}")
        success = restore_function(args.function, args.dry_run)

        if success and not args.dry_run:
            print("\n🔍 Verifying function status...")
            status = verify_function_status(args.function)

            if status.get("healthy"):
                print("✅ Function is healthy and ready")
            else:
                print(f"⚠️  Function status: {status}")

        sys.exit(0 if success else 1)

    # List all stopped functions
    stopped_functions = list_stopped_functions(args.project_tag)

    if not stopped_functions:
        print("\n✅ No stopped functions found!")
        print("   All services appear to be running normally.")
        sys.exit(0)

    print(f"\n📋 Found {len(stopped_functions)} stopped function(s):")
    for func in stopped_functions:
        protected_marker = " [PROTECTED]" if func["protected"] else ""
        print(f"   - {func['name']}{protected_marker}")

    # Filter out protected functions if requested
    if args.skip_protected:
        original_count = len(stopped_functions)
        stopped_functions = [f for f in stopped_functions if not f["protected"]]
        skipped_count = original_count - len(stopped_functions)
        if skipped_count > 0:
            print(f"\n⏭️  Skipping {skipped_count} protected function(s)")

    if not stopped_functions:
        print("\n✅ No functions to restore after filtering")
        sys.exit(0)

    # Confirm restoration
    if not args.dry_run and not args.yes:
        print(f"\n⚠️  About to restore {len(stopped_functions)} function(s)")
        response = input("   Continue? (yes/no): ")
        if response.lower() != "yes":
            print("   Aborted.")
            sys.exit(0)

    # Restore functions
    print("\n🚀 Restoring functions...")
    success_count = 0
    failed_count = 0

    for func in stopped_functions:
        if restore_function(func["name"], args.dry_run):
            success_count += 1
        else:
            failed_count += 1

    # Summary
    print("\n📊 Restoration Summary:")
    print(f"   ✅ Successful: {success_count}")
    print(f"   ❌ Failed: {failed_count}")

    # Verify status if not dry run
    if not args.dry_run and success_count > 0:
        print("\n🔍 Verifying function status...")

        healthy_count = 0
        unhealthy_count = 0

        for func in stopped_functions:
            status = verify_function_status(func["name"])

            if status.get("healthy"):
                healthy_count += 1
                print(f"   ✅ {func['name']}: Healthy")
            else:
                unhealthy_count += 1
                state = status.get("state", "Unknown")
                print(f"   ⚠️  {func['name']}: {state}")

        print("\n📊 Health Check Summary:")
        print(f"   ✅ Healthy: {healthy_count}")
        print(f"   ⚠️  Unhealthy: {unhealthy_count}")

        if unhealthy_count > 0:
            print("\n⚠️  Some functions may need additional time to become active")
            print("   Check CloudWatch Logs for details")

    print("\n✅ Recovery complete!")

    if not args.dry_run:
        print("\n📝 Next Steps:")
        print("   1. Verify services are working correctly")
        print("   2. Check CloudWatch Logs for any errors")
        print("   3. Review what caused the budget breach")
        print("   4. Consider adjusting budget limits if needed")


if __name__ == "__main__":
    main()
