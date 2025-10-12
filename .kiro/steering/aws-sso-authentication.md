---
title: AWS SSO Authentication
inclusion: always
---

# AWS SSO Authentication

## CRITICAL: Never Use Long-Lived Access Keys

For security reasons, this project **NEVER** uses long-lived AWS access keys (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY). All AWS authentication must be done through AWS SSO.

## Setup AWS SSO (One-Time Configuration)

Configure AWS SSO for your development environment:

```bash
# Configure AWS SSO profile (interactive setup)
aws configure sso

# Follow the prompts to configure:
# - SSO start URL (provided by your AWS administrator)
# - SSO region (typically us-east-1)
# - Account ID and role name
# - CLI default region (us-east-1)
# - Output format (json recommended)
# - Profile name (e.g., "soccer-analytics-dev")
```

## Daily Development Workflow

Before running any AWS commands or tests:

```bash
# Login to AWS SSO (required before each development session)
aws sso login --profile <your-profile-name>

# Verify authentication is working
aws sts get-caller-identity --profile <your-profile-name>

# Expected output shows your AWS account and role
{
  "UserId": "AROAXXXXXXXXXXXXXXXXX:user@example.com",
  "Account": "123456789012",
  "Arn": "arn:aws:sts::123456789012:assumed-role/RoleName/user@example.com"
}
```

## Using AWS SSO with boto3

boto3 automatically uses credentials from your active SSO session:

```python
import boto3

# No explicit credentials needed - boto3 uses SSO session automatically
client = boto3.client('bedrock-runtime', region_name='us-east-1')

# For specific profile (if you have multiple)
session = boto3.Session(profile_name='soccer-analytics-dev')
client = session.client('bedrock-runtime', region_name='us-east-1')
```

## Running Tests with AWS SSO

All manual tests require active AWS SSO authentication:

```bash
# Step 1: Login to AWS SSO
aws sso login --profile <your-profile-name>

# Step 2: Run your test
uv run python test_pdf_processor.py data/samples/sample-schedule.pdf

# Step 3: If you get authentication errors, re-login
aws sso login --profile <your-profile-name>
```

## Session Management

AWS SSO sessions typically last 8-12 hours:

```bash
# Check if session is still valid
aws sts get-caller-identity --profile <your-profile-name>

# If expired, you'll see an error - just re-login
aws sso login --profile <your-profile-name>

# Logout (optional - sessions expire automatically)
aws sso logout --profile <your-profile-name>
```

## Environment Variables

**DO NOT SET** these environment variables:
- ❌ AWS_ACCESS_KEY_ID
- ❌ AWS_SECRET_ACCESS_KEY
- ❌ BEDROCK_API_KEY

**OPTIONALLY SET** these for profile selection:
- ✅ AWS_PROFILE (to specify which SSO profile to use)
- ✅ AWS_REGION (defaults to us-east-1)

```bash
# Optional: Set default profile for current session
export AWS_PROFILE=soccer-analytics-dev
export AWS_REGION=us-east-1

# Now you can run commands without --profile flag
aws sts get-caller-identity
uv run python test_agent.py "predict next game"
```

## Troubleshooting

### "Unable to locate credentials"
```bash
# Solution: Login to AWS SSO
aws sso login --profile <your-profile-name>
```

### "Token has expired"
```bash
# Solution: Re-login to refresh session
aws sso login --profile <your-profile-name>
```

### "Profile not found"
```bash
# Solution: Configure SSO profile
aws configure sso
```

### "Access Denied" errors
```bash
# Solution: Verify your SSO role has required permissions
aws sts get-caller-identity --profile <your-profile-name>

# Contact your AWS administrator to grant:
# - Bedrock access (bedrock:InvokeModel)
# - DynamoDB access (dynamodb:PutItem, dynamodb:Query)
# - S3 access (s3:GetObject, s3:PutObject)
```

## CI/CD Authentication

For automated deployments (GitHub Actions, etc.), use OIDC providers instead of access keys:

```yaml
# Example GitHub Actions workflow
- name: Configure AWS credentials
  uses: aws-actions/configure-aws-credentials@v4
  with:
    role-to-assume: arn:aws:iam::123456789012:role/GitHubActionsRole
    aws-region: us-east-1
```

## Security Best Practices

1. **Never commit credentials** to version control
2. **Use separate profiles** for different environments (dev, staging, prod)
3. **Enable MFA** on your SSO provider
4. **Regularly review** IAM permissions for your SSO roles
5. **Use least privilege** - only request permissions you need
6. **Logout when done** (optional, but good practice for shared machines)

## Documentation References

- [AWS SSO Configuration Guide](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html)
- [boto3 SSO Credentials](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html#aws-sso)
- [AWS SSO Best Practices](https://docs.aws.amazon.com/singlesignon/latest/userguide/best-practices.html)
