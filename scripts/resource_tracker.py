#!/usr/bin/env python3
"""
Resource Tracker for Soccer Analytics AI Agent

This script helps track, monitor, and cleanup AWS resources across different environments.
"""

import boto3  # type: ignore
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import argparse


class ResourceTracker:
    """Track and manage AWS resources for the soccer analytics project."""

    def __init__(self, profile: Optional[str] = None):
        """Initialize the resource tracker with AWS session."""
        session = boto3.Session(profile_name=profile) if profile else boto3.Session()
        self.ec2 = session.client("ec2")
        self.s3 = session.client("s3")
        self.dynamodb = session.client("dynamodb")
        self.lambda_client = session.client("lambda")
        self.cloudformation = session.client("cloudformation")
        self.sts = session.client("sts")

        # Get current account info
        self.account_id = self.sts.get_caller_identity()["Account"]

    def get_project_resources(self) -> Dict[str, List]:
        """Get all resources tagged with the soccer analytics project."""
        resources: Dict[str, List] = {
            "stacks": [],
            "s3_buckets": [],
            "dynamodb_tables": [],
            "lambda_functions": [],
            "ec2_instances": [],
        }

        # Get CloudFormation stacks
        stacks = self.cloudformation.list_stacks(
            StackStatusFilter=["CREATE_COMPLETE", "UPDATE_COMPLETE"]
        )

        for stack in stacks["StackSummaries"]:
            if "soccer-analytics" in stack["StackName"]:
                stack_detail = self.cloudformation.describe_stacks(
                    StackName=stack["StackName"]
                )["Stacks"][0]

                resources["stacks"].append(
                    {
                        "name": stack["StackName"],
                        "status": stack["StackStatus"],
                        "created": stack["CreationTime"],
                        "tags": {
                            tag["Key"]: tag["Value"]
                            for tag in stack_detail.get("Tags", [])
                        },
                    }
                )

        # Get S3 buckets
        buckets = self.s3.list_buckets()
        for bucket in buckets["Buckets"]:
            try:
                tags = self.s3.get_bucket_tagging(Bucket=bucket["Name"])
                tag_dict = {tag["Key"]: tag["Value"] for tag in tags["TagSet"]}
                if tag_dict.get("Project") == "soccer-analytics":
                    resources["s3_buckets"].append(
                        {
                            "name": bucket["Name"],
                            "created": bucket["CreationDate"],
                            "tags": tag_dict,
                        }
                    )
            except self.s3.exceptions.NoSuchTagSet:
                # Check if bucket name contains project identifier
                if "soccer-analytics" in bucket["Name"]:
                    resources["s3_buckets"].append(
                        {
                            "name": bucket["Name"],
                            "created": bucket["CreationDate"],
                            "tags": {},
                        }
                    )

        # Get DynamoDB tables
        tables = self.dynamodb.list_tables()
        for table_name in tables["TableNames"]:
            if "soccer-analytics" in table_name:
                table_info = self.dynamodb.describe_table(TableName=table_name)
                resources["dynamodb_tables"].append(
                    {
                        "name": table_name,
                        "status": table_info["Table"]["TableStatus"],
                        "created": table_info["Table"]["CreationDateTime"],
                        "tags": {},  # Would need to call list_tags_of_resource for actual tags
                    }
                )

        # Get Lambda functions
        functions = self.lambda_client.list_functions()
        for func in functions["Functions"]:
            if "soccer-analytics" in func["FunctionName"]:
                resources["lambda_functions"].append(
                    {
                        "name": func["FunctionName"],
                        "runtime": func["Runtime"],
                        "modified": func["LastModified"],
                        "tags": {},  # Would need to call list_tags for actual tags
                    }
                )

        return resources

    def get_resources_by_environment(self, environment: str) -> Dict[str, List]:
        """Get resources filtered by environment tag."""
        all_resources = self.get_project_resources()
        filtered_resources = {}

        for resource_type, resources in all_resources.items():
            filtered_resources[resource_type] = [
                resource
                for resource in resources
                if resource.get("tags", {}).get("Environment") == environment
            ]

        return filtered_resources

    def get_resources_by_owner(self, owner: str) -> Dict[str, List]:
        """Get resources filtered by owner tag."""
        all_resources = self.get_project_resources()
        filtered_resources = {}

        for resource_type, resources in all_resources.items():
            filtered_resources[resource_type] = [
                resource
                for resource in resources
                if resource.get("tags", {}).get("Owner") == owner
            ]

        return filtered_resources

    def find_old_test_resources(self, days_old: int = 7) -> Dict[str, List]:
        """Find test resources older than specified days."""
        cutoff_date = datetime.now() - timedelta(days=days_old)
        test_resources = self.get_resources_by_environment("test")
        old_resources: Dict[str, List] = {}

        for resource_type, resources in test_resources.items():
            old_resources[resource_type] = []
            for resource in resources:
                created_date = resource.get("created")
                if created_date and created_date < cutoff_date:
                    old_resources[resource_type].append(resource)

        return old_resources

    def cleanup_old_test_resources(self, days_old: int = 7, dry_run: bool = True):
        """Cleanup old test resources."""
        old_resources = self.find_old_test_resources(days_old)

        print(
            f"{'DRY RUN: ' if dry_run else ''}Cleaning up test resources older than {days_old} days..."
        )

        # Cleanup CloudFormation stacks (this will cleanup most resources)
        for stack in old_resources["stacks"]:
            print(f"{'Would delete' if dry_run else 'Deleting'} stack: {stack['name']}")
            if not dry_run:
                try:
                    self.cloudformation.delete_stack(StackName=stack["name"])
                    print(f"Initiated deletion of stack: {stack['name']}")
                except Exception as e:
                    print(f"Error deleting stack {stack['name']}: {e}")

        # Cleanup standalone S3 buckets
        for bucket in old_resources["s3_buckets"]:
            print(
                f"{'Would delete' if dry_run else 'Deleting'} S3 bucket: {bucket['name']}"
            )
            if not dry_run:
                try:
                    # Empty bucket first
                    objects = self.s3.list_objects_v2(Bucket=bucket["name"])
                    if "Contents" in objects:
                        delete_keys = [
                            {"Key": obj["Key"]} for obj in objects["Contents"]
                        ]
                        self.s3.delete_objects(
                            Bucket=bucket["name"], Delete={"Objects": delete_keys}
                        )

                    self.s3.delete_bucket(Bucket=bucket["name"])
                    print(f"Deleted S3 bucket: {bucket['name']}")
                except Exception as e:
                    print(f"Error deleting S3 bucket {bucket['name']}: {e}")

    def generate_cost_report(self) -> Dict:
        """Generate a cost report by environment and owner."""
        # This would integrate with AWS Cost Explorer API
        # For now, return a placeholder structure
        return {
            "total_cost": 0.0,
            "by_environment": {"dev": 0.0, "test": 0.0, "prod": 0.0},
            "by_owner": {},
            "by_resource_type": {
                "lambda": 0.0,
                "s3": 0.0,
                "dynamodb": 0.0,
                "agentcore": 0.0,
            },
        }

    def print_resource_summary(self):
        """Print a summary of all project resources."""
        resources = self.get_project_resources()

        print(
            f"\n=== Soccer Analytics Project Resources (Account: {self.account_id}) ==="
        )

        for resource_type, resource_list in resources.items():
            if resource_list:
                print(f"\n{resource_type.upper().replace('_', ' ')}:")
                for resource in resource_list:
                    name = resource["name"]
                    env = resource.get("tags", {}).get("Environment", "unknown")
                    owner = resource.get("tags", {}).get("Owner", "unknown")
                    created = resource.get("created", "unknown")
                    print(
                        f"  - {name} (env: {env}, owner: {owner}, created: {created})"
                    )
            else:
                print(f"\n{resource_type.upper().replace('_', ' ')}: None found")


def main():
    """Main function to run resource tracking operations."""
    parser = argparse.ArgumentParser(
        description="Track and manage soccer analytics AWS resources"
    )
    parser.add_argument("--profile", help="AWS profile to use")
    parser.add_argument("--environment", help="Filter by environment (dev/test/prod)")
    parser.add_argument("--owner", help="Filter by owner")
    parser.add_argument(
        "--cleanup-old",
        type=int,
        metavar="DAYS",
        help="Cleanup test resources older than DAYS",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting",
    )
    parser.add_argument(
        "--cost-report", action="store_true", help="Generate cost report"
    )

    args = parser.parse_args()

    tracker = ResourceTracker(profile=args.profile)

    if args.cleanup_old:
        tracker.cleanup_old_test_resources(
            days_old=args.cleanup_old, dry_run=args.dry_run
        )
    elif args.cost_report:
        report = tracker.generate_cost_report()
        print(json.dumps(report, indent=2))
    elif args.environment:
        resources = tracker.get_resources_by_environment(args.environment)
        print(f"Resources in {args.environment} environment:")
        print(json.dumps(resources, indent=2, default=str))
    elif args.owner:
        resources = tracker.get_resources_by_owner(args.owner)
        print(f"Resources owned by {args.owner}:")
        print(json.dumps(resources, indent=2, default=str))
    else:
        tracker.print_resource_summary()


if __name__ == "__main__":
    main()
