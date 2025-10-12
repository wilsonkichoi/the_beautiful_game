# Troubleshooting Guide

Complete troubleshooting guide for common issues.

## Table of Contents

1. [Infrastructure Issues](#infrastructure-issues)
2. [AgentCore Issues](#agentcore-issues)
3. [Streamlit UI Issues](#streamlit-ui-issues)
4. [Authentication Issues](#authentication-issues)
5. [Cost Issues](#cost-issues)

---

## Infrastructure Issues

### CDK Deploy Fails

**Error:** `Need to perform AWS calls for account XXX, but no credentials found`

**Solution:**
```bash
aws sso login --profile <your-profile>
cdk bootstrap --profile <your-profile>
```

### Stack Already Exists

**Error:** Stack already exists but in failed state

**Solution:**
```bash
cdk destroy --all
cdk deploy --all --outputs-file cdk-outputs.json
```

### Missing Configuration Files

**Error:** `cdk-outputs.json not found`

**Solution:**
```bash
# Regenerate outputs file
cdk deploy --all --outputs-file cdk-outputs.json
```

---

## AgentCore Issues

### Agent Not Found

**Error:** `ResourceNotFoundException: No endpoint or agent found`

**Solution:**
```bash
uv run python agentcore/deploy_agent.py
cat agentcore/agent_details.json
```

### Deployment Fails

**Error:** `AccessDeniedException: bedrock:InvokeModel`

**Solution:**
- Verify Bedrock access in your AWS account
- Check IAM permissions for your SSO role
- Ensure you're in us-east-1 region

### Rate Limiting Not Working

**Error:** `AccessDeniedException: dynamodb:PutItem`

**Solution:**
```bash
cd agentcore
uv run python update_iam_permissions.py
```

---

## Streamlit UI Issues

### ECS Task Fails

**Error:** ECS tasks keep failing

**Solution:**
```bash
# Check logs
aws logs tail /ecs/soccer-analytics --follow

# Rebuild with correct platform
docker buildx build --platform linux/amd64 -f streamlit_app/Dockerfile .
```

### Can't Access URL

**Error:** Can't access Streamlit

**Solution:**
```bash
# Get the public URL
./streamlit_app/get_ecs_url.sh

# Check service status
aws ecs describe-services --cluster <cluster> --services <service>
```

### Login Fails

**Error:** `User not found`

**Solution:**
```bash
# Load environment variables
source streamlit_app/load_env.sh

# Verify user exists
USER_POOL_ID=$(cat cdk-outputs.json | grep -o '"UserPoolId": "[^"]*"' | cut -d'"' -f4)
aws cognito-idp list-users --user-pool-id $USER_POOL_ID

# Create user if missing
./scripts/create_test_user.sh $USER_POOL_ID testuser TestPass123! test@example.com
```

---

## Authentication Issues

### "Unable to locate credentials"

**Solution:**
```bash
aws sso login --profile <your-profile>
```

### "Token has expired"

**Solution:**
```bash
aws sso login --profile <your-profile>
```

### "User does not exist"

**Solution:**
- Verify username is correct
- Check user exists in Cognito
- Verify user status is CONFIRMED

### "Session expired"

**Solution:**
- Normal after 1 hour
- Just login again

---

## Cost Issues

### Unexpected Charges

**Solution:**
```bash
# Pause all resources
uv run python scripts/pause_resources.py --all

# View current resources
uv run python scripts/show_resources.py

# Full cleanup if needed
./scripts/cleanup_all.sh
```

### Budget Alerts

**Solution:**
- Check AWS Cost Explorer
- Review CloudWatch alarms
- Pause unused resources

---

## Quick Diagnostics

### Check All Resources

```bash
# View deployed resources
uv run python scripts/show_resources.py

# Validate deployment
uv run python scripts/validate_deployment.py
```

### Check Logs

```bash
# Lambda logs
aws logs tail /aws/lambda/soccer-analytics-pdf-processor --follow

# AgentCore logs
aws logs tail /aws/bedrock-agentcore/soccer-analytics-agent --follow

# ECS logs
aws logs tail /ecs/soccer-analytics --follow
```

### Check Configuration

```bash
# CDK outputs
cat cdk-outputs.json | jq

# AgentCore details
cat agentcore/agent_details.json | jq

# Streamlit config
uv run python streamlit_app/test_config.py
```

---

## Getting Help

If you're still stuck:

1. **Check Configuration:**
   ```bash
   uv run python scripts/validate_deployment.py
   ```

2. **Check Logs:**
   ```bash
   aws logs tail <log-group> --follow
   ```

3. **Check AWS Status:**
   ```bash
   aws sts get-caller-identity
   ```

4. **Review Documentation:**
   - [Deployment Guide](../deployment/DEPLOYMENT_GUIDE.md)
   - [Security Guide](security.md)
   - [Testing Guide](testing.md)

---

## References

- [AWS CloudWatch Logs](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/)
- [AWS Troubleshooting](https://docs.aws.amazon.com/troubleshooting/)
- [Project README](../../README.md)
