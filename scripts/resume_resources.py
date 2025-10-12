#!/usr/bin/env python3
"""
Resume paused AWS resources.

This script resumes compute resources that were paused by pause_resources.py.
It restores ECS services, Lambda functions, and Cognito users to their
previous state.

Usage:
    uv run python scripts/resume_resources.py --all
    uv run python scripts/resume_resources.py --ecs --lambda
    uv run python scripts/resume_resources.py --cognito
"""

import argparse
import boto3
import sys
import time
from botocore.exceptions import ClientError


class ResourceResumer:
    """Resume paused AWS resources."""

    def __init__(self):
        self.ecs = boto3.client("ecs")
        self.ec2 = boto3.client("ec2")
        self.lambda_client = boto3.client("lambda")
        self.cognito = boto3.client("cognito-idp")
        self.sts = boto3.client("sts")

        # Get stack name
        account_id = self.sts.get_caller_identity()["Account"]
        self.stack_name = f"soccer-analytics-{account_id[-8:]}"

        # Track resumed resources
        self.resumed_resources = []
        self.cost_impact = 0.0
        self.ecs_endpoints = []

    def resume_ecs(self, desired_count: int = 1) -> bool:
        """Resume ECS services by setting desired count."""
        print("\n🔄 Resuming ECS services...")

        try:
            # Find soccer-analytics cluster
            clusters = self.ecs.list_clusters()
            cluster_arn = None

            for arn in clusters.get("clusterArns", []):
                if "soccer-analytics" in arn:
                    cluster_arn = arn
                    break

            if not cluster_arn:
                print("   ℹ️  No ECS cluster found")
                return True

            cluster_name = cluster_arn.split("/")[-1]
            print(f"   Found cluster: {cluster_name}")

            # Get services in cluster
            services = self.ecs.list_services(cluster=cluster_arn)

            if not services.get("serviceArns"):
                print("   ℹ️  No services found in cluster")
                return True

            # Resume each service
            for service_arn in services["serviceArns"]:
                service_name = service_arn.split("/")[-1]

                # Get current state
                service_details = self.ecs.describe_services(
                    cluster=cluster_arn, services=[service_arn]
                )

                if service_details.get("services"):
                    service = service_details["services"][0]
                    current_count = service["desiredCount"]

                    if current_count > 0:
                        print(
                            f"   ℹ️  Service {service_name} already running ({current_count} tasks)"
                        )
                        continue

                    # Update service to desired count
                    self.ecs.update_service(
                        cluster=cluster_arn,
                        service=service_name,
                        desiredCount=desired_count,
                    )

                    self.resumed_resources.append(
                        {
                            "type": "ECS",
                            "name": service_name,
                            "cluster": cluster_name,
                            "new_count": desired_count,
                        }
                    )

                    # Estimate cost impact: ~$0.05/hour per task
                    self.cost_impact += desired_count * 0.05 * 24 * 30

                    print(
                        f"   ✓ Resumed service: {service_name} (starting {desired_count} tasks)"
                    )

            return True

        except ClientError as e:
            print(f"   ❌ Error resuming ECS: {e}")
            return False

    def resume_lambda(self) -> bool:
        """Resume Lambda functions by removing reserved concurrency limit."""
        print("\n🔄 Resuming Lambda functions...")

        try:
            # List all Lambda functions
            functions = self.lambda_client.list_functions()

            resumed_count = 0
            for func in functions["Functions"]:
                func_name = func["FunctionName"]

                # Only resume soccer-analytics functions
                if self.stack_name not in func_name:
                    continue

                # Check current concurrency
                try:
                    config = self.lambda_client.get_function_concurrency(
                        FunctionName=func_name
                    )
                    current_concurrency = config.get("ReservedConcurrentExecutions")

                    if current_concurrency != 0:
                        print(f"   ℹ️  Function {func_name} already active")
                        continue

                    # Remove reserved concurrency (allows normal invocations)
                    self.lambda_client.delete_function_concurrency(
                        FunctionName=func_name
                    )

                    self.resumed_resources.append({"type": "Lambda", "name": func_name})

                    print(f"   ✓ Resumed function: {func_name}")
                    resumed_count += 1

                except ClientError as e:
                    if e.response["Error"]["Code"] == "ResourceNotFoundException":
                        # No reserved concurrency set, already active
                        print(f"   ℹ️  Function {func_name} already active")
                    else:
                        raise

            if resumed_count == 0:
                print("   ℹ️  No Lambda functions found to resume")

            return True

        except ClientError as e:
            print(f"   ❌ Error resuming Lambda: {e}")
            return False

    def resume_cognito(self) -> bool:
        """Enable Cognito users (allow logins)."""
        print("\n🔄 Enabling Cognito users...")

        try:
            # Find user pool
            user_pools = self.cognito.list_user_pools(MaxResults=60)

            user_pool_id = None
            for pool in user_pools.get("UserPools", []):
                if self.stack_name in pool["Name"]:
                    user_pool_id = pool["Id"]
                    break

            if not user_pool_id:
                print("   ℹ️  No Cognito user pool found")
                return True

            print(f"   Found user pool: {user_pool_id}")

            # List all users
            users = self.cognito.list_users(UserPoolId=user_pool_id)

            enabled_count = 0
            for user in users.get("Users", []):
                username = user["Username"]

                # Check if already enabled
                if user.get("Enabled", True):
                    print(f"   ℹ️  User {username} already enabled")
                    continue

                # Enable user
                self.cognito.admin_enable_user(
                    UserPoolId=user_pool_id, Username=username
                )

                self.resumed_resources.append(
                    {"type": "Cognito", "name": username, "user_pool_id": user_pool_id}
                )

                print(f"   ✓ Enabled user: {username}")
                enabled_count += 1

            if enabled_count == 0:
                print("   ℹ️  No disabled users found to enable")

            return True

        except ClientError as e:
            print(f"   ❌ Error enabling Cognito users: {e}")
            return False

    def get_ecs_endpoints(self) -> None:
        """Get public IP addresses for running ECS tasks."""
        print("\n🌐 Getting ECS endpoints...")

        try:
            # Find soccer-analytics cluster
            clusters = self.ecs.list_clusters()
            cluster_arn = None

            for arn in clusters.get("clusterArns", []):
                if "soccer-analytics" in arn:
                    cluster_arn = arn
                    break

            if not cluster_arn:
                return

            cluster_name = cluster_arn.split("/")[-1]

            # Get services in cluster
            services = self.ecs.list_services(cluster=cluster_arn)

            if not services.get("serviceArns"):
                return

            # Get tasks for each service
            for service_arn in services["serviceArns"]:
                service_name = service_arn.split("/")[-1]

                # List tasks
                tasks = self.ecs.list_tasks(
                    cluster=cluster_arn,
                    serviceName=service_name,
                    desiredStatus="RUNNING",
                )

                if not tasks.get("taskArns"):
                    print(f"   ⏳ Service {service_name} has no running tasks yet")
                    continue

                # Describe tasks to get ENI
                task_details = self.ecs.describe_tasks(
                    cluster=cluster_arn, tasks=tasks["taskArns"]
                )

                for task in task_details.get("tasks", []):
                    # Get ENI from task attachments
                    eni_id = None
                    for attachment in task.get("attachments", []):
                        if attachment["type"] == "ElasticNetworkInterface":
                            for detail in attachment.get("details", []):
                                if detail["name"] == "networkInterfaceId":
                                    eni_id = detail["value"]
                                    break

                    if eni_id:
                        # Get public IP from ENI
                        try:
                            eni = self.ec2.describe_network_interfaces(
                                NetworkInterfaceIds=[eni_id]
                            )

                            if eni.get("NetworkInterfaces"):
                                public_ip = (
                                    eni["NetworkInterfaces"][0]
                                    .get("Association", {})
                                    .get("PublicIp")
                                )

                                if public_ip:
                                    endpoint = f"http://{public_ip}:8080"
                                    self.ecs_endpoints.append(
                                        {
                                            "service": service_name,
                                            "cluster": cluster_name,
                                            "endpoint": endpoint,
                                            "ip": public_ip,
                                        }
                                    )
                                    print(f"   ✓ {service_name}: {endpoint}")
                                else:
                                    print(
                                        f"   ℹ️  {service_name}: No public IP (may still be starting)"
                                    )
                        except ClientError:
                            pass

        except ClientError as e:
            print(f"   ⚠️  Could not retrieve endpoints: {e}")

    def verify_resumed(self) -> bool:
        """Verify that resources are actually resumed."""
        print("\n🔍 Verifying resumed resources...")

        # Wait a moment for services to start
        if any(r["type"] == "ECS" for r in self.resumed_resources):
            print("   ⏳ Waiting 10 seconds for ECS services to start...")
            time.sleep(10)

        all_verified = True

        # Verify ECS services
        for resource in self.resumed_resources:
            if resource["type"] == "ECS":
                try:
                    cluster = resource["cluster"]
                    service = resource["name"]
                    expected_count = resource["new_count"]

                    # Get service details
                    response = self.ecs.describe_services(
                        cluster=cluster, services=[service]
                    )

                    if response.get("services"):
                        service_info = response["services"][0]
                        desired_count = service_info["desiredCount"]
                        running_count = service_info["runningCount"]

                        if desired_count == expected_count:
                            if running_count == expected_count:
                                print(
                                    f"   ✓ ECS service {service} verified running ({running_count} tasks)"
                                )
                            else:
                                print(
                                    f"   ⏳ ECS service {service} starting ({running_count}/{expected_count} tasks)"
                                )
                        else:
                            print(
                                f"   ❌ ECS service {service} unexpected state (desired: {desired_count})"
                            )
                            all_verified = False

                except ClientError as e:
                    print(f"   ❌ Error verifying ECS service {service}: {e}")
                    all_verified = False

            # Verify Lambda functions
            elif resource["type"] == "Lambda":
                try:
                    func_name = resource["name"]

                    try:
                        config = self.lambda_client.get_function_concurrency(
                            FunctionName=func_name
                        )
                        concurrency = config.get("ReservedConcurrentExecutions")

                        if concurrency == 0:
                            print(f"   ❌ Lambda function {func_name} still paused")
                            all_verified = False
                        else:
                            print(f"   ✓ Lambda function {func_name} verified active")

                    except ClientError as e:
                        if e.response["Error"]["Code"] == "ResourceNotFoundException":
                            # No reserved concurrency = active
                            print(f"   ✓ Lambda function {func_name} verified active")
                        else:
                            raise

                except ClientError as e:
                    print(f"   ❌ Error verifying Lambda function {func_name}: {e}")
                    all_verified = False

            # Verify Cognito users
            elif resource["type"] == "Cognito":
                try:
                    username = resource["name"]
                    user_pool_id = resource["user_pool_id"]

                    user = self.cognito.admin_get_user(
                        UserPoolId=user_pool_id, Username=username
                    )

                    if user.get("Enabled", True):
                        print(f"   ✓ Cognito user {username} verified enabled")
                    else:
                        print(f"   ❌ Cognito user {username} still disabled")
                        all_verified = False

                except ClientError as e:
                    print(f"   ❌ Error verifying Cognito user {username}: {e}")
                    all_verified = False

        return all_verified

    def print_summary(self):
        """Print summary of resumed resources and cost impact."""
        print("\n" + "=" * 70)
        print("📊 RESUME SUMMARY")
        print("=" * 70)

        if not self.resumed_resources:
            print("\n⚠️  No resources were resumed")
            print("\nPossible reasons:")
            print("  - Resources already running")
            print("  - No paused resources found")
            print("  - Resources not deployed yet")
        else:
            print(f"\n✅ Resumed {len(self.resumed_resources)} resources:")

            # Group by type
            by_type = {}
            for resource in self.resumed_resources:
                res_type = resource["type"]
                if res_type not in by_type:
                    by_type[res_type] = []
                by_type[res_type].append(resource)

            for res_type, resources in by_type.items():
                print(f"\n   {res_type}:")
                for resource in resources:
                    if res_type == "ECS":
                        print(
                            f"      • {resource['name']} (running {resource['new_count']} tasks)"
                        )
                    elif res_type == "Lambda":
                        print(f"      • {resource['name']}")
                    elif res_type == "Cognito":
                        print(f"      • {resource['name']}")

            print(f"\n💰 Estimated monthly cost impact: ${self.cost_impact:.2f}")
            print("\n📝 All data preserved:")
            print("   ✓ S3 buckets (PDF files)")
            print("   ✓ DynamoDB tables (game data)")
            print("   ✓ Cognito users (authentication data)")

        # Display ECS endpoints if available
        if self.ecs_endpoints:
            print("\n🌐 ECS Service Endpoints:")
            for endpoint_info in self.ecs_endpoints:
                print(f"\n   Service: {endpoint_info['service']}")
                print(f"   URL:     {endpoint_info['endpoint']}")
                print(f"   IP:      {endpoint_info['ip']}")
            print("\n   💡 Note: ECS tasks get new IPs each time they restart")

        print("\n⏸️  To pause resources again:")
        print("   uv run python scripts/pause_resources.py --all")

        print("\n" + "=" * 70 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Resume paused AWS resources")
    parser.add_argument(
        "--all", action="store_true", help="Resume all resources (ECS, Lambda, Cognito)"
    )
    parser.add_argument("--ecs", action="store_true", help="Resume ECS services only")
    parser.add_argument(
        "--lambda", action="store_true", help="Resume Lambda functions only"
    )
    parser.add_argument(
        "--cognito", action="store_true", help="Enable Cognito users only"
    )
    parser.add_argument(
        "--ecs-count",
        type=int,
        default=1,
        help="Number of ECS tasks to run (default: 1)",
    )

    args = parser.parse_args()

    # If no specific flags, show help
    # Note: argparse converts --lambda to args.lambda (not lambda_)
    lambda_flag = getattr(args, "lambda")
    if not (args.all or args.ecs or lambda_flag or args.cognito):
        parser.print_help()
        sys.exit(1)

    # Confirm action
    print("\n" + "=" * 70)
    print("▶️  RESUME AWS RESOURCES")
    print("=" * 70)
    print("\nThis will resume compute resources and restore service.")
    print("\nResources to resume:")
    if args.all or args.ecs:
        print(f"  ✓ ECS services (AgentCore Runtime) - {args.ecs_count} tasks")
    if args.all or lambda_flag:
        print("  ✓ Lambda functions (PDF processor)")
    if args.all or args.cognito:
        print("  ✓ Cognito users (allow logins)")

    print(f"\n💰 Estimated monthly cost: ${args.ecs_count * 0.05 * 24 * 30:.2f}")

    response = input("\nContinue? (yes/no): ")
    if response.lower() != "yes":
        print("\n❌ Resume cancelled")
        sys.exit(0)

    # Resume resources
    resumer = ResourceResumer()
    success = True

    if args.all or args.ecs:
        success = resumer.resume_ecs(desired_count=args.ecs_count) and success

    if args.all or lambda_flag:
        success = resumer.resume_lambda() and success

    if args.all or args.cognito:
        success = resumer.resume_cognito() and success

    # Verify
    if success and resumer.resumed_resources:
        verified = resumer.verify_resumed()
        if not verified:
            print("\n⚠️  Some resources may not be fully resumed")
            print("   ECS services may take a few minutes to start")
            success = False

    # Get ECS endpoints if ECS was resumed
    if any(r["type"] == "ECS" for r in resumer.resumed_resources):
        resumer.get_ecs_endpoints()

    # Print summary
    resumer.print_summary()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
