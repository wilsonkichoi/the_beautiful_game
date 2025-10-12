# AWS Cognito Authentication System

## Overview

The Soccer Analytics AI Agent uses AWS Cognito for user authentication and authorization. The system provides:

- **User Pool**: Username/password authentication with secure password policies
- **Identity Pool**: Temporary AWS credential generation for authenticated users
- **IAM Roles**: Fine-grained access control for AgentCore Runtime and data resources
- **Token Management**: Automatic token refresh and session management

## Architecture

```
┌─────────────┐
│   User      │
└──────┬──────┘
       │ 1. Login (username/password)
       ▼
┌─────────────────────┐
│  Cognito User Pool  │
│  - Authentication   │
│  - Password Policy  │
└──────┬──────────────┘
       │ 2. JWT Tokens (ID, Access, Refresh)
       ▼
┌─────────────────────┐
│ Cognito Identity    │
│ Pool                │
│ - Credential        │
│   Exchange          │
└──────┬──────────────┘
       │ 3. Temporary AWS Credentials
       ▼
┌─────────────────────┐
│  IAM Role           │
│  - AgentCore Access │
│  - DynamoDB Read    │
│  - Bedrock Access   │
└──────┬──────────────┘
       │ 4. Invoke Services
       ▼
┌─────────────────────┐
│  AWS Services       │
│  - AgentCore        │
│  - DynamoDB         │
│  - Bedrock          │
└─────────────────────┘
```

## Components

### 1. Cognito User Pool

**Purpose**: Manages user authentication with username/password

**Configuration**:
- Sign-in: Username or email
- Password Policy:
  - Minimum length: 8 characters
  - Requires: lowercase, uppercase, digits
  - Optional: symbols
- Auto-verify: Email addresses
- Auth Flows: USER_PASSWORD_AUTH, USER_SRP_AUTH

**CDK Resource**: `SoccerAnalyticsStack.user_pool`

### 2. Cognito User Pool Client

**Purpose**: Application client for authentication requests

**Configuration**:
- No client secret (public client)
- Enabled auth flows:
  - USER_PASSWORD_AUTH (username/password)
  - USER_SRP_AUTH (Secure Remote Password)
- Token expiration: Default (1 hour for access tokens)

**CDK Resource**: `SoccerAnalyticsStack.user_pool_client`

### 3. Cognito Identity Pool

**Purpose**: Exchanges Cognito tokens for temporary AWS credentials

**Configuration**:
- Unauthenticated access: Disabled
- Identity providers: Cognito User Pool
- Role mapping: Authenticated users → IAM role

**CDK Resource**: `SoccerAnalyticsStack.identity_pool`

### 4. IAM Role for Authenticated Users

**Purpose**: Defines permissions for authenticated users

**Permissions**:
- **Bedrock Access**:
  - `bedrock:InvokeAgent` - Call AgentCore Runtime
  - `bedrock:InvokeModel` - Use Claude Sonnet 4.5
- **DynamoDB Access**:
  - `dynamodb:GetItem` - Read game data
  - `dynamodb:Query` - Query game data
  - `dynamodb:Scan` - Scan game data

**CDK Resource**: `SoccerAnalyticsStack.authenticated_role`

## Authentication Flow

### 1. User Login

```python
from cognito_auth import CognitoAuthenticator

authenticator = CognitoAuthenticator(
    user_pool_id="us-east-1_ABC123",
    client_id="abc123def456",
    identity_pool_id="us-east-1:abc-123-def",
    region="us-east-1"
)

# Authenticate user
auth_data = authenticator.authenticate("username", "password")
# Returns: {
#   "id_token": "eyJraWQ...",
#   "access_token": "eyJraWQ...",
#   "refresh_token": "eyJjdHk...",
#   "expires_in": 3600,
#   "expires_at": "2025-10-09T12:00:00",
#   "username": "username"
# }
```

### 2. Get AWS Credentials

```python
# Exchange ID token for AWS credentials
credentials = authenticator.get_aws_credentials(auth_data["id_token"])
# Returns: {
#   "access_key_id": "ASIA...",
#   "secret_access_key": "...",
#   "session_token": "...",
#   "expiration": "2025-10-09T13:00:00",
#   "identity_id": "us-east-1:abc-123"
# }
```

### 3. Use AWS Services

```python
import boto3

# Create Bedrock client with temporary credentials
bedrock = boto3.client(
    "bedrock-runtime",
    region_name="us-east-1",
    aws_access_key_id=credentials["access_key_id"],
    aws_secret_access_key=credentials["secret_access_key"],
    aws_session_token=credentials["session_token"]
)

# Invoke AgentCore Runtime
response = bedrock.invoke_agent(
    agentId="AGENT123",
    agentAliasId="ALIAS123",
    sessionId="session-123",
    inputText="Predict the next game outcome"
)
```

### 4. Token Refresh

```python
# Refresh tokens when they expire
new_tokens = authenticator.refresh_tokens(auth_data["refresh_token"])
# Returns: {
#   "id_token": "eyJraWQ...",
#   "access_token": "eyJraWQ...",
#   "expires_in": 3600,
#   "expires_at": "2025-10-09T13:00:00"
# }
```

## Session Management

The `SessionManager` class provides automatic token refresh and credential management:

```python
from cognito_auth import SessionManager

session = SessionManager(authenticator)

# Login
session_info = session.login("username", "password")

# Check if session is valid (auto-refreshes if needed)
if session.is_session_valid():
    # Get AWS credentials (auto-refreshes if needed)
    credentials = session.get_aws_credentials()
    
    # Use credentials...

# Logout
session.logout()
```

## Deployment

### 1. Deploy CDK Stack

```bash
cd infrastructure
cdk deploy
```

This creates:
- Cognito User Pool
- User Pool Client
- Identity Pool
- IAM Role for authenticated users

### 2. Get Resource IDs

```bash
# Save outputs to file
cdk deploy --outputs-file outputs.json

# View outputs
cat outputs.json
```

Example output:
```json
{
  "SoccerAnalyticsStack": {
    "UserPoolId": "us-east-1_ABC123",
    "UserPoolClientId": "abc123def456",
    "IdentityPoolId": "us-east-1:abc-123-def-456"
  }
}
```

### 3. Create Test User

```bash
# Using helper script
./scripts/create_test_user.sh \
  us-east-1_ABC123 \
  testuser \
  TestPass123! \
  test@example.com

# Or using AWS CLI directly
aws cognito-idp admin-create-user \
  --user-pool-id us-east-1_ABC123 \
  --username testuser \
  --user-attributes Name=email,Value=test@example.com \
  --message-action SUPPRESS

aws cognito-idp admin-set-user-password \
  --user-pool-id us-east-1_ABC123 \
  --username testuser \
  --password TestPass123! \
  --permanent
```

## Testing

### Manual Testing

```bash
# Set environment variables
export COGNITO_USER_POOL_ID=us-east-1_ABC123
export COGNITO_CLIENT_ID=abc123def456
export COGNITO_IDENTITY_POOL_ID=us-east-1:abc-123-def
export AWS_REGION=us-east-1

# Run test suite
uv run python tests/test_cognito_auth.py \
  --username testuser \
  --password TestPass123!
```

### Test Coverage

The test suite validates:
1. ✅ User authentication with username/password
2. ✅ Token validation
3. ✅ User information retrieval
4. ✅ AWS credential exchange
5. ✅ Bedrock access with temporary credentials
6. ✅ Token refresh
7. ✅ Session manager functionality

### Expected Output

```
================================================================================
  Test 1: User Authentication
================================================================================
✅ Authentication successful!
ℹ️  Username: testuser
ℹ️  Token expires at: 2025-10-09T12:00:00
ℹ️  ID Token (first 50 chars): eyJraWQiOiJxxx...
ℹ️  Access Token (first 50 chars): eyJraWQiOiJxxx...

================================================================================
  Test 2: Token Validation
================================================================================
✅ Token is valid!

[... more tests ...]

================================================================================
  Test Summary
================================================================================
✅ PASS - Authentication
✅ PASS - Token Validation
✅ PASS - Get User Info
✅ PASS - AWS Credential Exchange
✅ PASS - Bedrock Access
✅ PASS - Token Refresh
✅ PASS - Session Manager

Total: 7/7 tests passed

✅ 🎉 All tests passed!
```

## Integration with Streamlit

### Frontend Authentication

```python
import streamlit as st
from cognito_auth import create_authenticator_from_env, SessionManager

# Initialize authenticator
authenticator = create_authenticator_from_env()
session = SessionManager(authenticator)

# Login form
if not st.session_state.get("authenticated", False):
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit and username and password:
            try:
                session_info = session.login(username, password)
                st.session_state.authenticated = True
                st.session_state.session = session
                st.success("Login successful!")
                st.rerun()
            except Exception as e:
                st.error(f"Login failed: {str(e)}")
else:
    # User is authenticated
    st.write(f"Welcome, {st.session_state.session.session_data['username']}!")
    
    # Get AWS credentials for AgentCore calls
    credentials = st.session_state.session.get_aws_credentials()
    
    # Use credentials to call AgentCore...
```

## Security Best Practices

### 1. Password Policy

- Minimum 8 characters
- Requires uppercase, lowercase, and digits
- Consider adding symbol requirement for production

### 2. Token Storage

- **Never** store tokens in:
  - Git repositories
  - Browser localStorage (use sessionStorage)
  - Unencrypted files
- Use secure session storage in Streamlit
- Clear tokens on logout

### 3. Credential Management

- Temporary credentials expire after 1 hour
- Automatically refresh before expiration
- Never log or expose credentials
- Use IAM roles with least privilege

### 4. User Management

- Enable MFA for production users
- Implement account lockout after failed attempts
- Use email verification for new accounts
- Regularly audit user access

### 5. Monitoring

- Log authentication attempts
- Monitor for suspicious activity
- Set up CloudWatch alarms for:
  - Failed login attempts
  - Unusual credential usage
  - Token refresh failures

## Troubleshooting

### Authentication Fails

**Error**: `NotAuthorizedException: Invalid username or password`

**Solutions**:
1. Verify username and password are correct
2. Check if user exists: `aws cognito-idp admin-get-user --user-pool-id <ID> --username <USER>`
3. Verify user status is CONFIRMED
4. Reset password if needed

### Token Validation Fails

**Error**: `NotAuthorizedException: Access Token has expired`

**Solutions**:
1. Use refresh token to get new access token
2. Implement automatic token refresh
3. Check token expiration before use

### Credential Exchange Fails

**Error**: `InvalidIdentityPoolConfigurationException`

**Solutions**:
1. Verify Identity Pool ID is correct
2. Check User Pool is configured as identity provider
3. Verify IAM role is attached to Identity Pool
4. Check role trust policy allows cognito-identity.amazonaws.com

### Bedrock Access Denied

**Error**: `AccessDeniedException: User is not authorized to perform: bedrock:InvokeAgent`

**Solutions**:
1. Verify IAM role has bedrock permissions
2. Check resource ARN in policy matches agent ARN
3. Verify temporary credentials are not expired
4. Check if AgentCore Runtime is deployed

## Cost Considerations

### Cognito Pricing (us-east-1)

- **User Pool**: Free for first 50,000 MAUs (Monthly Active Users)
- **Identity Pool**: Free (pay only for AWS services accessed)
- **Advanced Security**: $0.05 per MAU (optional, not enabled)

### Expected Costs for POC

- **Users**: < 10 test users
- **Monthly Cost**: $0 (within free tier)
- **Authentication Requests**: Unlimited within free tier

## References

- [AWS Cognito User Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-identity-pools.html)
- [AWS Cognito Identity Pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html)
- [Cognito Authentication Flow](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-authentication-flow.html)
- [IAM Roles for Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/iam-roles.html)
