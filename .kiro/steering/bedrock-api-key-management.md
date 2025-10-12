---
title: Bedrock API Key Management
inclusion: always
---

# AWS Bedrock Authentication

## AWS SSO Authentication (Required)

For local development and testing, **ALWAYS use AWS SSO authentication**. Never use long-lived access keys or secret keys for security reasons.

### Setup AWS SSO

Configure AWS SSO for your development environment:

```bash
# Configure AWS SSO (one-time setup)
aws configure sso

# Login to AWS SSO before running any AWS commands
aws sso login --profile <your-profile-name>

# Verify authentication
aws sts get-caller-identity --profile <your-profile-name>
```

**Reference**: [AWS SSO Configuration Documentation](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html)

### Usage in Local Development

#### Code Implementation
Use AWS SSO credentials with boto3 (credentials are automatically loaded from SSO session):

```python
import boto3

# Configure Bedrock client using AWS SSO credentials
# boto3 automatically uses credentials from active SSO session
bedrock_client = boto3.client(
    'bedrock-runtime',
    region_name='us-east-1'
)

# Alternative: Use with Strands framework
from strands import Agent
from strands.models import BedrockModel

bedrock_model = BedrockModel(
    model_id="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    temperature=0.0,
    max_tokens=5000,
)

agent = Agent(model=bedrock_model)
```

### Benefits of AWS SSO Authentication

1. **Enhanced Security**: No long-lived credentials stored locally
2. **Automatic Credential Rotation**: SSO sessions expire and require re-authentication
3. **Centralized Access Management**: IT can manage access through SSO provider
4. **Audit Trail**: Better tracking of API usage through SSO logs
5. **Multi-Account Support**: Easy switching between AWS accounts

### Integration with Project

#### Local Testing Configuration
boto3 automatically uses AWS SSO credentials from your active session:

```python
import boto3

class Config:
    """Configuration for AWS services"""
    
    def get_bedrock_client(self):
        """Get Bedrock client using AWS SSO credentials"""
        # boto3 automatically uses credentials from active SSO session
        return boto3.client('bedrock-runtime', region_name='us-east-1')
```

#### Development Workflow
1. Login to AWS SSO: `aws sso login --profile <your-profile-name>`
2. Verify authentication: `aws sts get-caller-identity --profile <your-profile-name>`
3. Run local tests: `uv run python test_agent.py "predict next Culture FC vs LBFC game"`
4. SSO session remains active until expiration (typically 8-12 hours)

### Security Best Practices

- **Never use long-lived access keys** - always use AWS SSO
- **Never commit credentials** to version control
- **Re-authenticate when session expires** - typically every 8-12 hours
- **Use separate AWS profiles** for different environments (dev, staging, prod)
- **Enable MFA** on your SSO provider for additional security

### Troubleshooting

#### Common Issues
- **Session Expiration**: Re-login with `aws sso login --profile <your-profile-name>`
- **Region Mismatch**: Ensure your AWS profile is configured for us-east-1
- **Permission Errors**: Verify your SSO role has Bedrock access permissions
- **Profile Not Found**: Run `aws configure sso` to set up your profile

#### Verification Commands
```bash
# Verify current authentication status
aws sts get-caller-identity --profile <your-profile-name>

# Test Bedrock access
aws bedrock list-foundation-models --region us-east-1 --profile <your-profile-name>

# Check SSO session status
aws sso logout --profile <your-profile-name>  # Logout
aws sso login --profile <your-profile-name>   # Re-login
```

This approach provides secure, temporary access to Bedrock services for local development using enterprise-grade SSO authentication.