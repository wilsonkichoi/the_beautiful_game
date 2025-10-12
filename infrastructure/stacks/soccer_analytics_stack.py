"""
Main Soccer Analytics Stack

This stack creates the core application infrastructure including:
- AgentCore Runtime
- S3 buckets for PDF storage
- DynamoDB tables for game data
- Lambda functions for PDF processing
- Cognito for authentication
"""

from aws_cdk import (
    Stack,
    Tags,
    Duration,
    aws_s3 as s3,
    aws_s3_notifications as s3n,
    aws_dynamodb as dynamodb,
    aws_lambda as lambda_,
    aws_cognito as cognito,
    aws_iam as iam,
    aws_logs as logs,
    RemovalPolicy,
)
from constructs import Construct
from constructs import Construct


class SoccerAnalyticsStack(Stack):
    """Main application stack for Soccer Analytics AI Agent (POC - Task 10.1 simplified)."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Add cost tracking tags to the entire stack
        self._add_cost_tracking_tags()

        # Create core infrastructure
        self._create_storage()
        self._create_authentication()
        self._create_processing_functions()
        # TODO: Add AgentCore Runtime when CDK constructs are available
        # self._create_agentcore_runtime()

        # Add stack outputs
        self._create_outputs()

    def _add_cost_tracking_tags(self) -> None:
        """Add cost tracking tags to all resources in this stack (task 10.1 simplified)."""
        Tags.of(self).add("Project", "soccer-analytics")
        Tags.of(self).add("ManagedBy", "CDK")
        Tags.of(self).add("CostCenter", "soccer-analytics-ai-agent")
        Tags.of(self).add("Application", "soccer-analytics")
        Tags.of(self).add("Purpose", "POC")

    def _create_storage(self) -> None:
        """Create S3 and DynamoDB storage."""

        # S3 bucket for PDF files
        self.pdf_bucket = s3.Bucket(
            self,
            "PdfBucket",
            bucket_name=f"{self.stack_name}-pdfs",
            versioned=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        # Add cost tracking tags to S3 bucket
        Tags.of(self.pdf_bucket).add("ResourceType", "storage")
        Tags.of(self.pdf_bucket).add("Purpose", "pdf-storage")

        # DynamoDB table for game data - UPDATED SCHEMA per task 6.1
        # PK="PK" (always "GAMES"), SK="created_on" (PDT timestamp)
        self.games_table = dynamodb.Table(
            self,
            "GamesTable",
            table_name=f"{self.stack_name}-games",
            partition_key=dynamodb.Attribute(
                name="PK", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="created_on", type=dynamodb.AttributeType.STRING
            ),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Add cost tracking tags to DynamoDB table
        Tags.of(self.games_table).add("ResourceType", "database")
        Tags.of(self.games_table).add("Purpose", "game-data")

        # DynamoDB table for resource tracking
        self.resources_table = dynamodb.Table(
            self,
            "ResourcesTable",
            table_name=f"{self.stack_name}-resources",
            partition_key=dynamodb.Attribute(
                name="resource_id", type=dynamodb.AttributeType.STRING
            ),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Add cost tracking tags to resource tracking table
        Tags.of(self.resources_table).add("ResourceType", "database")
        Tags.of(self.resources_table).add("Purpose", "resource-tracking")

        # DynamoDB table for rate limiting with TTL
        self.rate_limits_table = dynamodb.Table(
            self,
            "RateLimitsTable",
            table_name=f"{self.stack_name}-rate-limits",  # Consistent naming with developer prefix
            partition_key=dynamodb.Attribute(
                name="request_id", type=dynamodb.AttributeType.STRING
            ),
            time_to_live_attribute="ttl",  # Enable TTL for automatic cleanup
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,  # On-demand pricing
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Add cost tracking tags to rate limits table
        Tags.of(self.rate_limits_table).add("ResourceType", "database")
        Tags.of(self.rate_limits_table).add("Purpose", "rate-limiting")

    def _create_authentication(self) -> None:
        """Create Cognito authentication with IAM roles for authenticated users."""

        # User Pool with password policy
        self.user_pool = cognito.UserPool(
            self,
            "UserPool",
            user_pool_name=f"{self.stack_name}-users",
            sign_in_aliases=cognito.SignInAliases(
                username=True, email=True
            ),  # Allow both username and email sign-in
            auto_verify=cognito.AutoVerifiedAttrs(email=True),
            password_policy=cognito.PasswordPolicy(
                min_length=8,
                require_lowercase=True,
                require_uppercase=True,
                require_digits=True,
                require_symbols=False,
            ),
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Add cost tracking tags to User Pool
        Tags.of(self.user_pool).add("ResourceType", "authentication")
        Tags.of(self.user_pool).add("Purpose", "user-authentication")

        # User Pool Client with USER_PASSWORD_AUTH enabled
        self.user_pool_client = self.user_pool.add_client(
            "UserPoolClient",
            user_pool_client_name=f"{self.stack_name}-client",
            auth_flows=cognito.AuthFlow(
                user_password=True,  # Enable USER_PASSWORD_AUTH
                user_srp=True,  # Enable SRP auth
            ),
            generate_secret=False,  # No client secret for public clients
        )

        # Identity Pool (create before IAM role so we can reference it)
        self.identity_pool = cognito.CfnIdentityPool(
            self,
            "IdentityPool",
            identity_pool_name=f"{self.stack_name}-identity",
            allow_unauthenticated_identities=False,
            cognito_identity_providers=[
                cognito.CfnIdentityPool.CognitoIdentityProviderProperty(
                    client_id=self.user_pool_client.user_pool_client_id,
                    provider_name=self.user_pool.user_pool_provider_name,
                )
            ],
        )

        # Add cost tracking tags to Identity Pool
        Tags.of(self.identity_pool).add("ResourceType", "authentication")
        Tags.of(self.identity_pool).add("Purpose", "identity-pool")

        # Create IAM managed policy for AgentCore Runtime execution role
        # This policy will be attached to the AgentCore Runtime execution role after deployment
        self.agentcore_policy = iam.ManagedPolicy(
            self,
            "AgentCoreRuntimePolicy",
            managed_policy_name=f"{self.stack_name}-agentcore-runtime-policy",
            description="Permissions for AgentCore Runtime to access DynamoDB tables and Bedrock models",
            statements=[
                # DynamoDB permissions for game data
                iam.PolicyStatement(
                    sid="DynamoDBGameDataAccess",
                    effect=iam.Effect.ALLOW,
                    actions=[
                        "dynamodb:GetItem",
                        "dynamodb:PutItem",
                        "dynamodb:Query",
                        "dynamodb:Scan",
                        "dynamodb:UpdateItem",
                        "dynamodb:DeleteItem",
                        "dynamodb:DescribeTable",
                    ],
                    resources=[
                        self.games_table.table_arn,
                        f"{self.games_table.table_arn}/index/*",
                    ],
                ),
                # DynamoDB permissions for rate limiting
                iam.PolicyStatement(
                    sid="DynamoDBRateLimitsAccess",
                    effect=iam.Effect.ALLOW,
                    actions=[
                        "dynamodb:GetItem",
                        "dynamodb:PutItem",
                        "dynamodb:Query",
                        "dynamodb:Scan",
                        "dynamodb:UpdateItem",
                        "dynamodb:DeleteItem",
                        "dynamodb:DescribeTable",
                        "dynamodb:UpdateTimeToLive",
                    ],
                    resources=[self.rate_limits_table.table_arn],
                ),
                # Bedrock model access
                iam.PolicyStatement(
                    sid="BedrockModelAccess",
                    effect=iam.Effect.ALLOW,
                    actions=[
                        "bedrock:InvokeModel",
                        "bedrock:InvokeModelWithResponseStream",
                    ],
                    resources=[
                        f"arn:aws:bedrock:{self.region}::foundation-model/us.anthropic.claude-sonnet-4-5-*",
                        f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-*",
                    ],
                ),
            ],
        )

        # Add cost tracking tags to the policy
        Tags.of(self.agentcore_policy).add("ResourceType", "iam")
        Tags.of(self.agentcore_policy).add("Purpose", "agentcore-runtime-permissions")

        # Create IAM role for authenticated users (after Identity Pool so we can reference it)
        self.authenticated_role = iam.Role(
            self,
            "AuthenticatedRole",
            role_name=f"{self.stack_name}-authenticated-role",
            assumed_by=iam.FederatedPrincipal(
                "cognito-identity.amazonaws.com",
                conditions={
                    "StringEquals": {
                        "cognito-identity.amazonaws.com:aud": self.identity_pool.ref
                    },
                    "ForAnyValue:StringLike": {
                        "cognito-identity.amazonaws.com:amr": "authenticated"
                    },
                },
                assume_role_action="sts:AssumeRoleWithWebIdentity",
            ),
        )

        # Grant authenticated users access to AgentCore Runtime and Bedrock models
        # Note: AgentCore Runtime ARN will be added when runtime is deployed
        self.authenticated_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock:InvokeAgent",
                    "bedrock:InvokeModel",
                ],
                resources=[
                    # AgentCore Runtime ARN pattern
                    f"arn:aws:bedrock:{self.region}:{self.account}:agent/*",
                    # Claude Sonnet 4.5 model
                    f"arn:aws:bedrock:{self.region}::foundation-model/us.anthropic.claude-sonnet-4-5-*",
                ],
            )
        )

        # Grant authenticated users access to AgentCore Runtime (bedrock-agentcore service)
        self.authenticated_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock-agentcore:InvokeAgentRuntime",
                ],
                resources=[
                    # AgentCore Runtime ARN pattern
                    f"arn:aws:bedrock-agentcore:{self.region}:{self.account}:runtime/*",
                ],
            )
        )

        # Grant permission to list foundation models (no resource ARN needed for list operations)
        self.authenticated_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["bedrock:ListFoundationModels"],
                resources=["*"],  # List operations require wildcard
            )
        )

        # Grant read access to game data
        self.authenticated_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "dynamodb:GetItem",
                    "dynamodb:Query",
                    "dynamodb:Scan",
                ],
                resources=[self.games_table.table_arn],
            )
        )

        # Add cost tracking tags to authenticated role
        Tags.of(self.authenticated_role).add("ResourceType", "iam")
        Tags.of(self.authenticated_role).add("Purpose", "authenticated-user-access")

        # Attach authenticated role to Identity Pool
        cognito.CfnIdentityPoolRoleAttachment(
            self,
            "IdentityPoolRoleAttachment",
            identity_pool_id=self.identity_pool.ref,
            roles={"authenticated": self.authenticated_role.role_arn},
        )

    def _create_processing_functions(self) -> None:
        """Create Lambda functions for PDF processing."""

        # CloudWatch Log Group for PDF processor with retention policy
        self.pdf_processor_log_group = logs.LogGroup(
            self,
            "PdfProcessorLogGroup",
            log_group_name=f"/aws/lambda/{self.stack_name}-pdf-processor",
            retention=logs.RetentionDays.ONE_WEEK,  # 7 days retention for cost control
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Add cost tracking tags to log group
        Tags.of(self.pdf_processor_log_group).add("ResourceType", "logging")
        Tags.of(self.pdf_processor_log_group).add("Purpose", "lambda-logs")

        # PDF processing Lambda with proper configuration per task 6.1
        # Use Docker bundling to include dependencies from requirements.txt
        # Copy src/ directory to avoid code duplication (task 10.1)
        self.pdf_processor = lambda_.Function(
            self,
            "PdfProcessor",
            function_name=f"{self.stack_name}-pdf-processor",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,  # Use ARM64 for better performance
            handler="pdf_processor_handler.handler",
            code=lambda_.Code.from_asset(
                ".",  # Start from project root to access both lambda_functions/ and src/
                bundling={
                    "image": lambda_.Runtime.PYTHON_3_12.bundling_image,
                    "platform": "linux/arm64",  # Match Lambda ARM64 architecture
                    "command": [
                        "bash",
                        "-c",
                        # Install dependencies with ARM64-compatible wheels
                        "pip install --platform manylinux2014_aarch64 --only-binary=:all: -r lambda_functions/requirements.txt -t /asset-output && "
                        # Copy Lambda handlers only (not duplicates)
                        "cp lambda_functions/pdf_processor_handler.py /asset-output/ && "
                        "cp lambda_functions/pdf_processor.py /asset-output/ && "
                        "cp lambda_functions/kill_switch_handler.py /asset-output/ && "
                        # Copy shared src/ directory
                        "cp -r src /asset-output/",
                    ],
                },
            ),
            timeout=Duration.minutes(15),  # 15 minutes for large PDFs
            memory_size=3008,  # Maximum memory for better performance
            environment={
                "GAMES_TABLE_NAME": self.games_table.table_name,
                # AWS_REGION is automatically available in Lambda runtime
            },
            log_group=self.pdf_processor_log_group,  # Use explicit log group
        )

        # Add cost tracking tags to Lambda function
        Tags.of(self.pdf_processor).add("ResourceType", "compute")
        Tags.of(self.pdf_processor).add("Purpose", "pdf-processing")

        # Grant S3 read permissions
        self.pdf_bucket.grant_read(self.pdf_processor)

        # Grant DynamoDB write permissions
        self.games_table.grant_write_data(self.pdf_processor)

        # Grant Bedrock permissions for Claude Sonnet 4.5 (both streaming and non-streaming)
        # Cross-region inference profiles route to different regions, so allow all regions
        self.pdf_processor.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream",
                ],
                resources=[
                    # Allow all regions for foundation models (cross-region routing)
                    "arn:aws:bedrock:*::foundation-model/us.anthropic.claude-sonnet-4-5-*",
                    "arn:aws:bedrock:*::foundation-model/anthropic.claude-sonnet-4-5-*",
                    # Allow all regions for inference profiles
                    f"arn:aws:bedrock:*:{self.account}:inference-profile/us.anthropic.claude-sonnet-4-5-*",
                    f"arn:aws:bedrock:*:{self.account}:inference-profile/anthropic.claude-sonnet-4-5-*",
                ],
            )
        )

        # Configure S3 event notification to trigger Lambda on .pdf uploads
        self.pdf_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.LambdaDestination(self.pdf_processor),
            s3.NotificationKeyFilter(suffix=".pdf"),
        )

        # Add CloudWatch monitoring metrics and alarms
        self._add_lambda_monitoring()

    def _add_lambda_monitoring(self) -> None:
        """Add CloudWatch monitoring for Lambda functions."""
        from aws_cdk import aws_cloudwatch as cloudwatch
        from aws_cdk import aws_cloudwatch_actions as cloudwatch_actions

        # Create CloudWatch alarms for Lambda errors
        error_alarm = cloudwatch.Alarm(
            self,
            "PdfProcessorErrorAlarm",
            alarm_name=f"{self.stack_name}-pdf-processor-errors",
            alarm_description="Alert when PDF processor Lambda has errors",
            metric=self.pdf_processor.metric_errors(
                statistic=cloudwatch.Stats.SUM, period=Duration.minutes(5)
            ),
            threshold=1,
            evaluation_periods=1,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )

        # Note: SNS notifications removed for POC (task 10.1)

        # Create alarm for Lambda throttles
        throttle_alarm = cloudwatch.Alarm(
            self,
            "PdfProcessorThrottleAlarm",
            alarm_name=f"{self.stack_name}-pdf-processor-throttles",
            alarm_description="Alert when PDF processor Lambda is throttled",
            metric=self.pdf_processor.metric_throttles(
                statistic=cloudwatch.Stats.SUM, period=Duration.minutes(5)
            ),
            threshold=1,
            evaluation_periods=1,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )

        # Note: SNS notifications removed for POC (task 10.1)

        # Create alarm for Lambda duration (approaching timeout)
        duration_alarm = cloudwatch.Alarm(
            self,
            "PdfProcessorDurationAlarm",
            alarm_name=f"{self.stack_name}-pdf-processor-duration",
            alarm_description="Alert when PDF processor Lambda duration is high",
            metric=self.pdf_processor.metric_duration(
                statistic=cloudwatch.Stats.AVERAGE, period=Duration.minutes(5)
            ),
            threshold=Duration.minutes(12).to_milliseconds(),  # 80% of 15 min timeout
            evaluation_periods=1,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )

        # Note: SNS notifications removed for POC (task 10.1)

    def _create_outputs(self) -> None:
        """Create CloudFormation outputs for easy access to resource identifiers."""
        from aws_cdk import CfnOutput

        # Cognito outputs
        CfnOutput(
            self,
            "UserPoolId",
            value=self.user_pool.user_pool_id,
            description="Cognito User Pool ID",
            export_name=f"{self.stack_name}-user-pool-id",
        )

        CfnOutput(
            self,
            "UserPoolClientId",
            value=self.user_pool_client.user_pool_client_id,
            description="Cognito User Pool Client ID",
            export_name=f"{self.stack_name}-client-id",
        )

        CfnOutput(
            self,
            "IdentityPoolId",
            value=self.identity_pool.ref,
            description="Cognito Identity Pool ID",
            export_name=f"{self.stack_name}-identity-pool-id",
        )

        # Storage outputs
        CfnOutput(
            self,
            "PdfBucketName",
            value=self.pdf_bucket.bucket_name,
            description="S3 bucket for PDF files",
            export_name=f"{self.stack_name}-pdf-bucket",
        )

        CfnOutput(
            self,
            "GamesTableName",
            value=self.games_table.table_name,
            description="DynamoDB table for game data",
            export_name=f"{self.stack_name}-games-table",
        )

        CfnOutput(
            self,
            "RateLimitsTableName",
            value=self.rate_limits_table.table_name,
            description="DynamoDB table for rate limiting",
            export_name=f"{self.stack_name}-rate-limits-table",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimePolicyArn",
            value=self.agentcore_policy.managed_policy_arn,
            description="IAM policy ARN for AgentCore Runtime execution role",
            export_name=f"{self.stack_name}-agentcore-policy-arn",
        )

        # Print deployment summary (best practice: immediate feedback)
        self._print_deployment_summary()

    def _print_deployment_summary(self) -> None:
        """Print a helpful summary after stack synthesis."""
        print("\n" + "=" * 70)
        print("✅ STACK CONFIGURED SUCCESSFULLY")
        print("=" * 70)
        print("\n📦 Resources that will be created:")
        print("   ✓ S3 Bucket for PDF uploads")
        print("   ✓ DynamoDB tables (games data + rate limits)")
        print("   ✓ Lambda function (PDF processor)")
        print("   ✓ Cognito User Pool + Identity Pool")
        print("   ✓ IAM roles and policies")
        print("\n🚀 Next steps:")
        print("   1. Deploy: cdk deploy --outputs-file cdk-outputs.json")
        print("   2. Deploy AgentCore: cd agentcore && uv run python deploy_agent.py")
        print("   3. Check resources: uv run python scripts/show_resources.py")
        print("\n💡 Tip: Save outputs to cdk-outputs.json for easy access")
        print("=" * 70 + "\n")
