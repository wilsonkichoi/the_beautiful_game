# Soccer Analytics AI Agent - Deployment Guide

Complete deployment guide for the Soccer Analytics AI Agent system.

## Overview

This guide covers all aspects of deploying the Soccer Analytics AI Agent, from initial setup to production deployment, cost management, and cleanup.

## Deployment Components

### 1. Infrastructure (CDK)
- **Location**: `infrastructure/`
- **What**: Core AWS infrastructure (Cognito, DynamoDB, S3, Lambda)
- **Time**: ~5-10 minutes

### 2. AgentCore Runtime
- **Location**: `agentcore/`
- **What**: Bedrock AgentCore Runtime for AI agent
- **Time**: ~10-15 minutes (first time), ~5 minutes (subsequent)

### 3. Streamlit UI (Optional)
- **Location**: `streamlit_app/`
- **What**: Web interface on ECS Fargate
- **Time**: ~10-15 minutes

## Deployment Order

1. ✅ **Infrastructure first** - Provides Cognito, DynamoDB, etc.
2. ✅ **AgentCore second** - Requires infrastructure outputs
3. ✅ **Streamlit last** - Requires both infrastructure and AgentCore

## Table of Contents

1. [Quick Start](#quick-start)
2. [Prerequisites](#prerequisites)
3. [Infrastructure Deployment (CDK)](#infrastructure-deployment-cdk)
4. [AgentCore Runtime Deployment](#agentcore-runtime-deployment)
5. [Streamlit UI Deployment](#streamlit-ui-deployment-optional)
6. [Testing & Verification](#testing--verification)
7. [Cost Management](#cost-management)
8. [Cleanup](#cleanup)
9. [Troubleshooting](#troubleshooting)
10. [Command Reference](#command-reference)
11. [Next Steps](#next-steps)

---

## Quick Start

```bash
# 1. Deploy infrastructure
cdk deploy --all --outputs-file cdk-outputs.json

# 2. Deploy AgentCore Runtime
uv run python agentcore/deploy_agent.py

# 3. Verify deployment
uv run python scripts/validate_deployment.py

# 4. View resources
uv run python scripts/show_resources.py

# 5. Deploy Streamlit UI (optional)
uv run python streamlit_app/deploy_ecs.py
```

---

## Prerequisites

### Required Tools

- **Python 3.12+**: For running scripts and Lambda functions
- **uv**: Python package manager (`pip install uv`)
- **AWS CLI**: For AWS operations
- **AWS CDK**: For infrastructure deployment (`npm install -g aws-cdk`)
- **Docker**: For building container images

### AWS Account Setup

1. **AWS SSO Configured**:
   ```bash
   aws configure sso
   aws sso login --profile <your-profile>
   ```

2. **Bedrock Access Enabled**:
   - Ensure your AWS account has access to Amazon Bedrock
   - Claude Sonnet 4.5 model must be available in us-east-1

3. **IAM Permissions**:
   - DynamoDB: Create tables, read/write data
   - S3: Create buckets, upload/download files
   - Lambda: Create functions, update code
   - ECS: Create clusters, services, tasks
   - Cognito: Create user pools, identity pools
   - Bedrock: Invoke models

---

## Infrastructure Deployment (CDK)

### Simplified Naming Convention

All resources use a consistent naming pattern:

**Pattern:** `soccer-analytics-{last_8_digits_of_account_id}`

**Examples:**
- DynamoDB Table: `soccer-analytics-12345678-game-data`
- S3 Bucket: `soccer-analytics-12345678-schedules`
- ECS Cluster: `soccer-analytics-12345678-cluster`

**Benefits:**
- ✅ Automatic uniqueness per AWS account
- ✅ No environment variables needed
- ✅ Easy to identify and clean up
- ✅ Consistent across all resources

### Deploy Infrastructure

```bash
# 1. Bootstrap CDK (first time only)
cdk bootstrap

# 2. Deploy all stacks
cdk deploy --all --outputs-file cdk-outputs.json
```

**What Gets Created:**
- DynamoDB tables (GameData, RateLimits)
- S3 buckets (PDF schedules)
- Lambda functions (PDF processor)
- Cognito User Pool and Identity Pool
- IAM roles and policies
- CloudWatch log groups

**Deployment Time:** ~5-10 minutes

### Verify Deployment

```bash
# Quick validation
uv run python scripts/validate_deployment.py

# View all resources
uv run python scripts/show_resources.py

# Check CDK outputs
cat cdk-outputs.json
```

---

## AgentCore Runtime Deployment

### Deploy Agent

```bash
cd agentcore
uv run python deploy_agent.py
```

**What Happens:**
1. Configures agent with starter toolkit
2. Creates ECR repository (if needed)
3. Creates execution role (if needed)
4. Builds Docker image
5. Pushes to ECR
6. Deploys to AgentCore Runtime
7. Waits for deployment to complete
8. **Automatically adds IAM permissions** (DynamoDB + Bedrock)

**Deployment Time:** ~10-15 minutes (first time), ~5 minutes (subsequent)

### Test Deployed Agent

```bash
# Test locally first
uv run python agentcore/test_agent_locally.py

# Test deployed agent
uv run python agentcore/test_deployed_agent.py
```

### IAM Permissions

The deployment script automatically configures:

**DynamoDB Access:**
- `GameData` table: Read/write game schedule data
- `RateLimits` table: Read/write rate limiting data with TTL support

**Bedrock Model Access:**
- Claude Sonnet 4.5 models for AI analysis
- Streaming and non-streaming invocations

**Manual Permission Update (if needed):**
```bash
cd agentcore
uv run python update_iam_permissions.py
```

---

## Streamlit UI Deployment (Optional)

### Why ECS Fargate?

- ✅ **Native WebSocket support** - Required for Streamlit
- ✅ **Easy pause/resume** - Set desired count to 0 to stop charges
- ✅ **Full control** - Networking, scaling, configuration
- ✅ **Production-ready** - Auto-scaling, health checks, monitoring
- ✅ **Cost-effective** - Pay only when running, $0 when paused

### Deploy to ECS Fargate

```bash
uv run python streamlit_app/deploy_ecs.py
```

**What Gets Created:**
- ECS Cluster
- ECS Task Definition (1 vCPU, 2GB RAM)
- ECS Service
- Application Load Balancer (ALB)
- Target Group
- Security Groups
- IAM Task Role

**Deployment Time:** ~10-15 minutes

### Get Public URL

```bash
./streamlit_app/get_ecs_url.sh
```

### Pause/Resume

**Pause (stop charges):**
```bash
uv run python streamlit_app/deploy_ecs.py --pause
```

**Resume:**
```bash
uv run python streamlit_app/deploy_ecs.py --resume
```

---

## Testing & Verification

### Create Test User

```bash
# Get User Pool ID
USER_POOL_ID=$(cat cdk-outputs.json | grep -o '"UserPoolId": "[^"]*"' | cut -d'"' -f4)

# Create user
./scripts/create_test_user.sh $USER_POOL_ID testuser TestPass123! test@example.com
```

### Upload Sample PDF

```bash
# Get bucket name
BUCKET_NAME=$(cat cdk-outputs.json | grep -o '"PdfBucketName": "[^"]*"' | cut -d'"' -f4)

# Upload sample schedule
aws s3 cp data/samples/sample-schedule.pdf s3://$BUCKET_NAME/sample-schedule-$(date +%s).pdf
```

### Test Complete Workflow

```bash
# Test PDF extraction and agent query
uv run python scripts/manual_test.py test-all data/samples/sample-schedule.pdf
```

### Verify All Resources

```bash
# Show all deployed resources
uv run python scripts/show_resources.py

# Validate deployment health
uv run python scripts/validate_deployment.py
```

---

## Cost Management

### Monthly Cost Breakdown

**Running 24/7:**
- AgentCore Runtime: ~$50-100/month
- ECS Fargate (1 task): ~$15-20/month
- DynamoDB (on-demand): ~$5-10/month
- S3 Storage: ~$1-2/month
- CloudWatch Logs: ~$2-5/month
- **Total: ~$75-140/month**

**Paused (UI only):**
- AgentCore Runtime: ~$50-100/month
- DynamoDB (on-demand): ~$5-10/month
- S3 Storage: ~$1-2/month
- **Total: ~$55-115/month**

**Fully Paused:**
- DynamoDB (on-demand): ~$5-10/month
- S3 Storage: ~$1-2/month
- **Total: ~$5-15/month**

### Pause Resources

**Best Practice:** Pause compute resources when not in use to save costs while preserving all data.

```bash
# Pause all resources (ECS, Lambda, Cognito)
uv run python scripts/pause_resources.py --all

# Pause specific resources
uv run python scripts/pause_resources.py --ecs
uv run python scripts/pause_resources.py --lambda
uv run python scripts/pause_resources.py --cognito
```

**What gets paused:**
- ✅ ECS services (AgentCore Runtime) - stops all tasks
- ✅ Lambda functions - sets concurrency to 0
- ✅ Cognito users - disables all users

**What stays intact:**
- ✅ S3 buckets and data
- ✅ DynamoDB tables and data
- ✅ Cognito user data (just disabled)
- ✅ All IAM roles and policies

### Resume Resources

```bash
# Resume all resources
uv run python scripts/resume_resources.py --all

# Resume with custom ECS task count
uv run python scripts/resume_resources.py --all --ecs-count 2
```

---

## Cleanup

### Cleanup Order

**Important:** Clean up in reverse order of deployment (ECS → AgentCore → CDK)

### Automated Cleanup (Recommended)

```bash
cd scripts
./cleanup_all.sh
```

This script will:
- Delete ECS clusters and services
- Delete AgentCore runtime, CodeBuild, and S3 bucket
- Delete CDK stack (Lambda, DynamoDB, S3, Cognito)
- Delete ECR repositories
- Delete CloudWatch log groups
- Clean up local configuration files

### Manual Cleanup

```bash
# 1. Clean up ECS (if deployed)
CLUSTER_NAME=$(aws ecs list-clusters --query 'clusterArns[?contains(@, `soccer-analytics`)]' --output text | awk -F'/' '{print $2}')
if [ ! -z "$CLUSTER_NAME" ]; then
  SERVICE_NAME=$(aws ecs list-services --cluster $CLUSTER_NAME --query 'serviceArns[0]' --output text | awk -F'/' '{print $3}')
  
  aws ecs delete-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --force
  aws ecs delete-cluster --cluster $CLUSTER_NAME
fi

# 2. Clean up AgentCore
cd agentcore
uv run python cleanup_agent.py
aws codebuild delete-project --name bedrock-agentcore-soccer_analytics_agent-builder
CODEBUILD_BUCKET="bedrock-agentcore-codebuild-sources-$(aws sts get-caller-identity --query Account --output text)-us-east-1"
aws s3 rb "s3://$CODEBUILD_BUCKET" --force
cd ..

# 3. Delete CDK stack
cdk destroy $STACK_NAME

# 4. Clean up leftover resources
# ECR repositories
aws ecr delete-repository --repository-name soccer-analytics-streamlit --force
aws ecr delete-repository --repository-name bedrock-agentcore-soccer_analytics_agent --force

# CloudWatch log groups
aws logs describe-log-groups --query 'logGroups[?contains(logGroupName, `soccer-analytics`) || contains(logGroupName, `soccer_analytics`)].logGroupName' --output text 2>/dev/null | tr '\t' '\n' | while read -r LOG_GROUP; do
    if [ ! -z "$LOG_GROUP" ]; then
        echo "   Deleting log group: $LOG_GROUP"
        aws logs delete-log-group --log-group-name "$LOG_GROUP" 2>/dev/null && \
            echo -e "${GREEN}✓${NC} Deleted $LOG_GROUP" || true
    fi
done

# 5. Delete local files
rm cdk-outputs.json
rm agentcore/agent_details.json
rm agentcore/runtime_config.json
rm agentcore/.bedrock_agentcore.yaml
```

### Verify Cleanup

```bash
# Check no stacks remain
aws cloudformation list-stacks --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE

# Verify no S3 buckets remain
aws s3 ls | grep soccer-analytics

# Verify no Lambda functions remain
aws lambda list-functions --query "Functions[?contains(FunctionName, 'soccer-analytics')]"
```

---

## Troubleshooting

### CDK Deploy Fails

**Error:** `Need to perform AWS calls for account XXX, but no credentials found`

**Solution:**
```bash
aws sso login --profile <your-profile>
cdk bootstrap --profile <your-profile>
```

### AgentCore Deployment Fails

**Error:** `AccessDeniedException: bedrock:InvokeModel`

**Solution:**
- Verify Bedrock access in your AWS account
- Check IAM permissions for your SSO role
- Ensure you're in us-east-1 region

### ECS Deployment Fails

**Error:** `Cannot pull container image`

**Solution:**
```bash
# Verify ECR repository exists
aws ecr describe-repositories

# Rebuild and push image
docker build -t streamlit-app -f streamlit_app/Dockerfile .
docker tag streamlit-app:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/streamlit-app:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/streamlit-app:latest
```

### Streamlit Login Fails

**Error:** `User not found`

**Solution:**
```bash
# Verify user exists
aws cognito-idp list-users --user-pool-id $USER_POOL_ID

# Create user if missing
./scripts/create_test_user.sh $USER_POOL_ID testuser TestPass123! test@example.com
```

### Rate Limiting Not Working

**Error:** `AccessDeniedException: dynamodb:PutItem`

**Solution:**
```bash
# Update IAM permissions
cd agentcore
uv run python update_iam_permissions.py
```

### Missing Configuration Files

**Error:** `cdk-outputs.json not found`

**Solution:**
```bash
# Regenerate outputs file
cdk deploy --all --outputs-file cdk-outputs.json
```

---

## Command Reference

### Deployment Commands

```bash
# Infrastructure
cdk deploy --all --outputs-file cdk-outputs.json

# AgentCore
cd agentcore && uv run python deploy_agent.py

# Streamlit
uv run python streamlit_app/deploy_ecs.py
```

### Verification Commands

```bash
# Validate deployment
uv run python scripts/validate_deployment.py

# Show resources
uv run python scripts/show_resources.py

# Test agent
uv run python scripts/manual_test.py query "predict next game"
```

### Management Commands

```bash
# Pause resources
uv run python scripts/pause_resources.py --all

# Resume resources
uv run python scripts/resume_resources.py --all

# Cleanup
./scripts/cleanup_all.sh
```

---

## Next Steps

After successful deployment:

1. **Upload Game Schedules**: Add PDF schedules to S3
2. **Create Users**: Add Cognito users for your team
3. **Test Predictions**: Verify agent predictions are accurate
4. **Monitor Costs**: Set up billing alerts
5. **Optimize**: Adjust rate limits and resource sizes as needed

---

## References

- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
- [AgentCore Runtime Documentation](https://docs.aws.amazon.com/bedrock-agentcore/)
- [ECS Fargate Documentation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html)
- [Cognito Documentation](https://docs.aws.amazon.com/cognito/)
- [Project README](../../README.md)
