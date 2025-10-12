#!/usr/bin/env python3
"""
Pause AWS resources to reduce costs while preserving data.

This script pauses compute resources (ECS, Lambda) while keeping data services
(S3, DynamoDB, Cognito) intact. Use this for temporary cost savings without
losing any data.

Usage:
    uv run python scripts/pause_resources.py --all
    uv run python scripts/pause_resources.py --ecs --lambda
    uv run python scripts/pause_resources.py --cognito
"""

import argparse
import boto3
import sys
from botocore.exceptions import ClientError


class ResourcePauser:
    """Pause AWS resources to reduce costs."""

    def __init__(self):
        self.ecs = boto3.client("ecs")
        self.lambda_client = boto3.client("lambda")
        self.cognito = boto3.client("cognito-idp")
        self.sts = boto3.client("sts")

        # Get stack name
        account_id = self.sts.get_caller_identity()["Account"]
        self.stack_name = f"soccer-analytics-{account_id[-8:]}"

        # Track paused resources
        self.paused_resources = []
        self.cost_savings = 0.0

    def pause_ecs(self) -> bool:
        """Pause ECS services by setting desired count to 0."""
        print("\n🔄 Pausing ECS services...")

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
                print("   ℹ️  No services running in cluster")
                return True

            # Pause each service
            for service_arn in services["serviceArns"]:
                service_name = service_arn.split("/")[-1]

                # Get current state
                service_details = self.ecs.describe_services(
                    cluster=cluster_arn, services=[service_arn]
                )

                if service_details.get("services"):
                    service = service_details["services"][0]
                    current_count = service["desiredCount"]

                    if current_count == 0:
                        print(f"   ℹ️  Service {service_name} already paused")
                        continue

                    # Update service to 0 tasks
                    self.ecs.update_service(
                        cluster=cluster_arn, service=service_name, desiredCount=0
                    )

                    self.paused_resources.append(
                        {
                            "type": "ECS",
                            "name": service_name,
                            "cluster": cluster_name,
                            "previous_count": current_count,
                        }
                    )

                    # Estimate cost savings: ~$0.05/hour per task
                    self.cost_savings += current_count * 0.05 * 24 * 30

                    print(
                        f"   ✓ Paused service: {service_name} (was running {current_count} tasks)"
                    )

            return True

        except ClientError as e:
            print(f"   ❌ Error pausing ECS: {e}")
            return False

    def pause_lambda(self) -> bool:
        """Pause Lambda functions by setting reserved concurrency to 0."""
        print("\n🔄 Pausing Lambda functions...")

        try:
            # List all Lambda functions
            functions = self.lambda_client.list_functions()

            paused_count = 0
            for func in functions["Functions"]:
                func_name = func["FunctionName"]

                # Only pause soccer-analytics functions
                if self.stack_name not in func_name:
                    continue

                # Check current concurrency
                try:
                    config = self.lambda_client.get_function_concurrency(
                        FunctionName=func_name
                    )
                    current_concurrency = config.get("ReservedConcurrentExecutions")

                    if current_concurrency == 0:
                        print(f"   ℹ️  Function {func_name} already paused")
                        continue

                except ClientError:
                    # No reserved concurrency set
                    current_concurrency = None

                # Set reserved concurrency to 0 (prevents all invocations)
                self.lambda_client.put_function_concurrency(
                    FunctionName=func_name, ReservedConcurrentExecutions=0
                )

                self.paused_resources.append(
                    {
                        "type": "Lambda",
                        "name": func_name,
                        "previous_concurrency": current_concurrency,
                    }
                )

                # Lambda cost savings are minimal (pay per invocation)
                # But this prevents accidental invocations
                self.cost_savings += 0.01  # Nominal savings

                print(f"   ✓ Paused function: {func_name}")
                paused_count += 1

            if paused_count == 0:
                print("   ℹ️  No Lambda functions found to pause")

            return True

        except ClientError as e:
            print(f"   ❌ Error pausing Lambda: {e}")
            return False

    def pause_cognito(self) -> bool:
        """Disable Cognito users (prevents new logins)."""
        print("\n🔄 Disabling Cognito users...")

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

            disabled_count = 0
            for user in users.get("Users", []):
                username = user["Username"]

                # Check if already disabled
                if not user.get("Enabled", True):
                    print(f"   ℹ️  User {username} already disabled")
                    continue

                # Disable user
                self.cognito.admin_disable_user(
                    UserPoolId=user_pool_id, Username=username
                )

                self.paused_resources.append(
                    {"type": "Cognito", "name": username, "user_pool_id": user_pool_id}
                )

                print(f"   ✓ Disabled user: {username}")
                disabled_count += 1

            if disabled_count == 0:
                print("   ℹ️  No active users found to disable")

            # Cognito has minimal cost impact
            self.cost_savings += 0.01

            return True

        except ClientError as e:
            print(f"   ❌ Error disabling Cognito users: {e}")
            return False

    def verify_paused(self) -> bool:
        """Verify that resources are actually paused."""
        print("\n🔍 Verifying paused resources...")

        all_verified = True

        # Verify ECS services
        for resource in self.paused_resources:
            if resource["type"] == "ECS":
                try:
                    cluster = resource["cluster"]
                    service = resource["name"]

                    # Get service details
                    response = self.ecs.describe_services(
                        cluster=cluster, services=[service]
                    )

                    if response.get("services"):
                        current_count = response["services"][0]["desiredCount"]
                        if current_count == 0:
                            print(f"   ✓ ECS service {service} verified paused")
                        else:
                            print(
                                f"   ❌ ECS service {service} still running ({current_count} tasks)"
                            )
                            all_verified = False

                except ClientError as e:
                    print(f"   ❌ Error verifying ECS service {service}: {e}")
                    all_verified = False

            # Verify Lambda functions
            elif resource["type"] == "Lambda":
                try:
                    func_name = resource["name"]

                    config = self.lambda_client.get_function_concurrency(
                        FunctionName=func_name
                    )

                    concurrency = config.get("ReservedConcurrentExecutions")
                    if concurrency == 0:
                        print(f"   ✓ Lambda function {func_name} verified paused")
                    else:
                        print(
                            f"   ❌ Lambda function {func_name} not paused (concurrency: {concurrency})"
                        )
                        all_verified = False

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

                    if not user.get("Enabled", True):
                        print(f"   ✓ Cognito user {username} verified disabled")
                    else:
                        print(f"   ❌ Cognito user {username} still enabled")
                        all_verified = False

                except ClientError as e:
                    print(f"   ❌ Error verifying Cognito user {username}: {e}")
                    all_verified = False

        return all_verified

    def print_summary(self):
        """Print summary of paused resources and cost savings."""
        print("\n" + "=" * 70)
        print("📊 PAUSE SUMMARY")
        print("=" * 70)

        if not self.paused_resources:
            print("\n⚠️  No resources were paused")
            print("\nPossible reasons:")
            print("  - Resources already paused")
            print("  - No resources found matching criteria")
            print("  - Resources not deployed yet")
        else:
            print(f"\n✅ Paused {len(self.paused_resources)} resources:")

            # Group by type
            by_type = {}
            for resource in self.paused_resources:
                res_type = resource["type"]
                if res_type not in by_type:
                    by_type[res_type] = []
                by_type[res_type].append(resource)

            for res_type, resources in by_type.items():
                print(f"\n   {res_type}:")
                for resource in resources:
                    if res_type == "ECS":
                        print(
                            f"      • {resource['name']} (was {resource['previous_count']} tasks)"
                        )
                    elif res_type == "Lambda":
                        prev = resource["previous_concurrency"]
                        prev_str = f"was {prev}" if prev else "unreserved"
                        print(f"      • {resource['name']} ({prev_str})")
                    elif res_type == "Cognito":
                        print(f"      • {resource['name']}")

            print(f"\n💰 Estimated monthly savings: ${self.cost_savings:.2f}")
            print("\n📝 Data preserved:")
            print("   ✓ S3 buckets (PDF files)")
            print("   ✓ DynamoDB tables (game data)")
            print("   ✓ Cognito users (authentication data)")

        print("\n🔄 To resume resources:")
        print("   uv run python scripts/resume_resources.py --all")

        print("\n" + "=" * 70 + "\n")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Pause AWS resources to reduce costs while preserving data"
    )
    parser.add_argument(
        "--all", action="store_true", help="Pause all resources (ECS, Lambda, Cognito)"
    )
    parser.add_argument("--ecs", action="store_true", help="Pause ECS services only")
    parser.add_argument(
        "--lambda", action="store_true", help="Pause Lambda functions only"
    )
    parser.add_argument(
        "--cognito", action="store_true", help="Disable Cognito users only"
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
    print("⏸️  PAUSE AWS RESOURCES")
    print("=" * 70)
    print("\nThis will pause compute resources while preserving all data.")
    print("\nResources to pause:")
    if args.all or args.ecs:
        print("  ✓ ECS services (AgentCore Runtime)")
    if args.all or lambda_flag:
        print("  ✓ Lambda functions (PDF processor)")
    if args.all or args.cognito:
        print("  ✓ Cognito users (prevent logins)")

    print("\nData will be preserved:")
    print("  ✓ S3 buckets")
    print("  ✓ DynamoDB tables")
    print("  ✓ Cognito user data")

    response = input("\nContinue? (yes/no): ")
    if response.lower() != "yes":
        print("\n❌ Pause cancelled")
        sys.exit(0)

    # Pause resources
    pauser = ResourcePauser()
    success = True

    if args.all or args.ecs:
        success = pauser.pause_ecs() and success

    if args.all or lambda_flag:
        success = pauser.pause_lambda() and success

    if args.all or args.cognito:
        success = pauser.pause_cognito() and success

    # Verify
    if success and pauser.paused_resources:
        verified = pauser.verify_paused()
        if not verified:
            print("\n⚠️  Some resources may not be fully paused")
            success = False

    # Print summary
    pauser.print_summary()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
