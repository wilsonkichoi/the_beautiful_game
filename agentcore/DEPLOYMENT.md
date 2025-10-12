# AgentCore Deployment Guide

## Overview

This guide covers deploying the Soccer Analytics Agent to AWS Bedrock AgentCore Runtime using the official AWS SDK.

## Prerequisites

- Python 3.12+
- AWS CLI configured with SSO
- Active AWS SSO session
- Bedrock access enabled
- DynamoDB table created (task 2.2)

## Implementation

### Using Official AWS SDK

The implementation uses `bedrock-agentcore` (official SDK) instead of custom Flask:

```python
from bedrock_agentcore import BedrockAgentCoreApp

app = BedrockAgentCoreApp()

@app.entrypoint
def soccer_analytics_agent(payload):
    user_query = payload.get("prompt")
    agent = get_agent()
    result = agent.analyze_query(user_query)
    return result

if __name__ == '__main__':
    app.run()
```

**Benefits:**
- ✅ Zero infrastructure code
- ✅ Authentication handled by platform
- ✅ Built-in observability
- ✅ Production-ready out of the box
- ✅ 80% less code than Flask

## Deployment Steps

### 1. Login to AWS

```bash
aws sso login --profile <your-profile>
aws sts get-caller-identity --profile <your-profile>
```

### 2. Deploy Infrastructure (One-Time)

```bash
# Deploy CDK infrastructure (creates DynamoDB tables, Cognito, etc.)
cdk deploy --all --outputs-file cdk-outputs.json
```

### 3. Deploy Agent

```bash
cd agentcore
uv run python deploy_agent.py
```

This script will:
1. Configure the agent with starter toolkit
2. Create ECR repository (if needed)
3. Create execution role (if needed)
4. Build Docker image
5. Push to ECR
6. Deploy to AgentCore Runtime
7. Wait for deployment to complete
8. **Automatically add IAM permissions** (DynamoDB + Bedrock) ✨

Expected output:
```
🚀 Deploying Soccer Analytics Agent to AgentCore Runtime
============================================================

📍 Region: us-east-1

⚙️  Configuring agent: soccer-analytics-agent

✅ Configuration complete

🚀 Launching agent to AgentCore Runtime...

✅ Launch initiated

⏳ Waiting for deployment to complete...
   Status: CREATING
   Status: READY

✅ Deployment successful!

📋 Agent Details:
   - Name: soccer-analytics-agent
   - Status: READY
   - Region: us-east-1
   - ARN: arn:aws:bedrock-agentcore:us-east-1:123456789012:agent/abc123
```

### 4. Test Deployed Agent

```bash
uv run python test_deployed_agent.py
```

### 5. Cleanup (When Done)

```bash
uv run python cleanup_agent.py
```

## IAM Permissions

### Automatic Permission Management

The deployment script automatically configures all required IAM permissions. You no longer need to run manual permission scripts!

**What Gets Configured:**

1. **DynamoDB Access**:
   - `GameData` table: Read/write game schedule data
   - `RateLimits` table: Read/write rate limiting data with TTL support

2. **Bedrock Model Access**:
   - Claude Sonnet 4.5 models for AI analysis
   - Streaming and non-streaming invocations

### Manual Permission Update (If Needed)

If automatic attachment fails during deployment:

```bash
cd agentcore
uv run python update_iam_permissions.py
```

### Required Permissions

The AgentCore Runtime execution role needs these permissions:

**DynamoDB - GameData Table:**
```json
{
  "Effect": "Allow",
  "Action": [
    "dynamodb:GetItem",
    "dynamodb:PutItem",
    "dynamodb:Query",
    "dynamodb:Scan",
    "dynamodb:UpdateItem",
    "dynamodb:DeleteItem",
    "dynamodb:DescribeTable"
  ],
  "Resource": [
    "arn:aws:dynamodb:us-east-1:ACCOUNT:table/GameData",
    "arn:aws:dynamodb:us-east-1:ACCOUNT:table/GameData/index/*"
  ]
}
```

**DynamoDB - RateLimits Table:**
```json
{
  "Effect": "Allow",
  "Action": [
    "dynamodb:GetItem",
    "dynamodb:PutItem",
    "dynamodb:Query",
    "dynamodb:Scan",
    "dynamodb:UpdateItem",
    "dynamodb:DeleteItem",
    "dynamodb:DescribeTable",
    "dynamodb:UpdateTimeToLive"
  ],
  "Resource": "arn:aws:dynamodb:us-east-1:ACCOUNT:table/RateLimits"
}
```

**Bedrock Models:**
```json
{
  "Effect": "Allow",
  "Action": [
    "bedrock:InvokeModel",
    "bedrock:InvokeModelWithResponseStream"
  ],
  "Resource": [
    "arn:aws:bedrock:us-east-1::foundation-model/us.anthropic.claude-sonnet-4-5-*",
    "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-*"
  ]
}
```

## Manual Deployment

If the automated script fails, you can deploy manually:

```bash
# 1. Build Docker image
docker build -f agentcore/Dockerfile -t soccer-agent .

# 2. Tag for ECR
docker tag soccer-agent:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/soccer-analytics-agent:latest

# 3. Push to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/soccer-analytics-agent:latest

# 4. Deploy via AWS Console or CDK
```

## Verification

After deployment, verify the agent works:

```bash
# Test the deployed agent
cd agentcore
uv run python test_deployed_agent.py
```

Expected output:
- ✅ No "AccessDeniedException" errors
- ✅ Agent responds with soccer analytics
- ✅ Rate limiting works correctly

## Cleanup

### Quick Cleanup

To remove the deployed agent and all resources:

```bash
cd agentcore
uv run python cleanup_agent.py
```

This will automatically delete:
1. AgentCore Runtime endpoints
2. ECR repositories
3. IAM execution roles
4. CloudWatch log groups

### What Gets Cleaned Up

**1. AgentCore Runtime Endpoints**
- The deployed agent instance(s)
- Associated compute resources
- Runtime configuration

**2. ECR Repository**
- Docker images
- Repository configuration
- All image versions

**3. IAM Execution Role**
- IAM role created for the agent
- Attached managed policies
- Inline policies

**4. CloudWatch Log Groups**
- Agent runtime logs
- Execution logs
- Observability data

### Manual Cleanup

If the script fails, use these commands:

**List Agent Runtimes:**
```bash
aws bedrock-agentcore-control list-agent-runtimes --region us-east-1
```

**Delete Agent Runtime:**
```bash
aws bedrock-agentcore-control delete-agent-runtime \
  --agent-runtime-id <runtime-id> \
  --region us-east-1
```

**Delete ECR Repository:**
```bash
aws ecr delete-repository \
  --repository-name <repo-name> \
  --force \
  --region us-east-1
```

**Delete Execution Role:**
```bash
# List roles
aws iam list-roles \
  --query 'Roles[?contains(RoleName, `soccer-analytics`)].RoleName'

# List and detach managed policies
aws iam list-attached-role-policies --role-name <role-name>
aws iam detach-role-policy --role-name <role-name> --policy-arn <policy-arn>

# List and delete inline policies
aws iam list-role-policies --role-name <role-name>
aws iam delete-role-policy --role-name <role-name> --policy-name <policy-name>

# Delete role
aws iam delete-role --role-name <role-name>
```

**Delete CloudWatch Log Groups:**
```bash
# List log groups
aws logs describe-log-groups \
  --log-group-name-prefix /aws/bedrock-agentcore \
  --region us-east-1

# Delete log group
aws logs delete-log-group \
  --log-group-name <log-group-name> \
  --region us-east-1
```

### Verification After Cleanup

```bash
# Check agent runtimes
aws bedrock-agentcore-control list-agent-runtimes --region us-east-1

# Check ECR repositories
aws ecr describe-repositories --region us-east-1

# Check IAM roles
aws iam list-roles --query 'Roles[?contains(RoleName, `soccer-analytics`)].RoleName'

# Check CloudWatch log groups
aws logs describe-log-groups --log-group-name-prefix /aws/bedrock-agentcore --region us-east-1
```

Expected output: Empty lists or "ResourceNotFoundException"

## Troubleshooting

### Deployment Fails

**Error:** `AccessDeniedException`

**Solution:**
- Verify Bedrock access in your AWS account
- Check IAM permissions for your SSO role
- Ensure you're in us-east-1 region

**Error:** `ECR repository already exists`

**Solution:**
- Use existing repository
- Or delete and recreate: `aws ecr delete-repository --repository-name soccer-analytics-agent --force`

**Error:** `Deployment stuck in CREATING`

**Solution:**
- Wait up to 10 minutes for first deployment
- Check CloudWatch logs for errors
- Verify Docker image built successfully

### Invocation Fails

**Error:** `AgentNotFoundException`

**Solution:**
- Verify agent ID is correct
- Check agent status: `aws bedrock-agentcore-control list-agent-runtimes`

**Error:** `ThrottlingException`

**Solution:**
- Implement rate limiting (task 8.1)
- Reduce request frequency

**Error:** `AccessDeniedException: dynamodb:DescribeTable`

**Solution:**
```bash
cd agentcore
uv run python update_iam_permissions.py
```

### Cleanup Fails

**Error:** `ResourceNotFoundException`

**Solution:** Resource may already be deleted. Verify with list commands.

**Error:** `RepositoryNotEmptyException`

**Solution:** Force delete with `--force` flag:
```bash
aws ecr delete-repository --repository-name soccer-analytics-agent --force --region us-east-1
```

**Error:** `DeleteConflict` (IAM Role)

**Solution:** Detach policies first (see manual cleanup steps above)

## Cost Management

### Pause/Resume Strategy

**Pause (Stop Charges):**
```bash
# Delete the agent runtime (keeps ECR image and role)
aws bedrock-agentcore-control delete-agent-runtime \
  --agent-runtime-id <runtime-id> \
  --region us-east-1
```

**Resume:**
```bash
# Redeploy the agent
cd agentcore
uv run python deploy_agent.py
```

### Cost Considerations

**What Costs Money:**
- **AgentCore Runtime**: Charges while agent is deployed (compute time)
- **ECR Storage**: Charges for stored Docker images
- **CloudWatch Logs**: Charges for log storage and ingestion
- **Data Transfer**: Charges for data transfer

**What's Free:**
- **IAM Roles**: No charge
- **Deleted Resources**: No charge after deletion
- **API Calls**: Minimal cost for AWS API calls

**Recommendation:**
- Development/testing: Delete after each session
- Production: Keep deployed but monitor costs

## Resources Created

1. **AgentCore Runtime Endpoint** - The deployed agent instance
2. **ECR Repository** - Docker image storage
3. **IAM Execution Role** - Permissions for the agent
4. **CloudWatch Log Groups** - Agent logs

## Next Steps

After successful deployment:

1. **Set up Cognito** (Task 8.2) - User authentication
2. **Implement rate limiting** (Task 8.1) - Request throttling
3. **Build Streamlit UI** (Task 9) - User interface
4. **Monitor and optimize** (Task 11) - CloudWatch metrics

## References

- [Official SDK](https://github.com/aws/bedrock-agentcore-sdk-python)
- [Starter Toolkit](https://github.com/aws/bedrock-agentcore-starter-toolkit)
- [Samples](https://github.com/awslabs/amazon-bedrock-agentcore-samples)
- [Documentation](https://docs.aws.amazon.com/bedrock-agentcore/)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [DynamoDB IAM Permissions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/iam-policy-specific-table-indexes.html)
- [Bedrock IAM Permissions](https://docs.aws.amazon.com/bedrock/latest/userguide/security-iam.html)
