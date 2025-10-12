# Soccer Analytics AgentCore Runtime

Containerized AgentCore Runtime implementation using the official AWS Bedrock AgentCore SDK.

## Quick Start

```bash
# Deploy AgentCore Runtime
uv run python agentcore/deploy_agent.py

# Test locally
uv run python agentcore/test_agent_locally.py

# Test deployed
uv run python agentcore/test_deployed_agent.py
```

## Documentation

For complete documentation, see:
- **[Deployment Guide](../docs/deployment/DEPLOYMENT_GUIDE.md)** - Full deployment instructions
- **[Testing Guide](../docs/guides/testing.md)** - Testing procedures
- **[Troubleshooting](../docs/guides/troubleshooting.md)** - Common issues

## Overview

The AgentCore Runtime provides a secure, serverless hosting environment for the soccer analytics agent.

**Key Features:**
- Uses `bedrock_agentcore.runtime.BedrockAgentCoreApp` for deployment
- Wraps SoccerAnalyticsAgent (Strands framework) with `@app.entrypoint` decorator
- Authentication handled by AgentCore Runtime platform
- Zero infrastructure management
- Production-ready with built-in observability

## Architecture

```
┌─────────────────┐
│  Streamlit UI   │
│  (AWS Amplify)  │
└────────┬────────┘
         │ HTTPS
         ▼
┌──────────────────────────────────┐
│  AgentCore Runtime (AWS Managed) │
│                                   │
│  ┌────────────────────────────┐  │
│  │  BedrockAgentCoreApp       │  │
│  │  - HTTP Server             │  │
│  │  - Auth (built-in)         │  │
│  │  - Observability           │  │
│  └──────────┬─────────────────┘  │
│             │                     │
│  ┌──────────▼─────────────────┐  │
│  │  @app.entrypoint           │  │
│  │  soccer_analytics_agent()  │  │
│  └──────────┬─────────────────┘  │
│             │                     │
│  ┌──────────▼─────────────────┐  │
│  │  SoccerAnalyticsAgent      │  │
│  │  (Strands Framework)       │  │
│  └──────────┬─────────────────┘  │
│             │                     │
└─────────────┼─────────────────────┘
              │
              ▼
      ┌───────────────┐
      │  AWS Services │
      │  - Bedrock    │
      │  - DynamoDB   │
      └───────────────┘
```

## Quick Start

### Prerequisites

- Python 3.12+
- AWS CLI configured with SSO
- Active AWS SSO session: `aws sso login --profile <your-profile>`
- Bedrock access enabled in your AWS account
- DynamoDB table created (task 2.2)

### Step 1: Install Dependencies

```bash
cd agentcore
pip install -r requirements.txt
```

This installs:
- `bedrock-agentcore` - Official SDK
- `bedrock-agentcore-starter-toolkit` - Deployment toolkit
- `strands-agents` - AI agent framework
- `boto3` - AWS SDK

### Step 2: Test Locally

Before deploying, test the agent function directly:

```bash
uv run python test_agent_locally.py
```

Expected output:
```
🧪 Testing Soccer Analytics Agent Locally
==================================================

Test Query: predict next LBFC game

Processing...

✅ Result:
{
  "query": "predict next LBFC game",
  "result": "...",
  "timestamp": "2025-01-15T10:30:00",
  "llm_provider": "claude",
  "data_version": "2025-01-15T09:00:00-08:00"
}

✅ Agent test successful!
```

### Step 3: Deploy to AgentCore Runtime

Deploy the agent to AWS:

```bash
uv run python deploy_agent.py
```

This script will:
1. Configure the agent with the starter toolkit
2. Create ECR repository (if needed)
3. Create execution role (if needed)
4. Build Docker image
5. Push to ECR
6. Deploy to AgentCore Runtime
7. Wait for deployment to complete
8. **Automatically add IAM permissions** (DynamoDB + Bedrock)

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

### Step 4: Test the Deployed Agent

```bash
python test_deployed_agent.py <agent-id>
```

Replace `<agent-id>` with the ID from the deployment output.

### Step 5: Cleanup (When Done)

```bash
python cleanup_agent.py
```

## Usage

### Agent Invocation

The agent is invoked through the AgentCore Runtime platform using the AWS SDK (boto3) or AWS CLI.

#### Using boto3

```python
import boto3

client = boto3.client('bedrock-agentcore-runtime', region_name='us-east-1')

response = client.invoke_agent(
    agentId='<agent-id>',
    agentAliasId='<alias-id>',
    sessionId='<session-id>',
    inputText='predict next LBFC game'
)

print(response['completion'])
```

#### Payload Format

**Request Payload:**
```json
{
  "prompt": "predict next LBFC game",
  "games_data": [...] // Optional - fetches latest if not provided
}
```

**Response:**
```json
{
  "query": "predict next LBFC game",
  "result": "The next Culture FC vs LBFC game is scheduled for...",
  "timestamp": "2025-01-15T10:30:00",
  "llm_provider": "claude",
  "data_version": "2025-01-15T09:00:00-08:00"
}
```

### Authentication

Authentication is handled by the AgentCore Runtime platform:

1. User authenticates with Cognito User Pool (username/password)
2. Cognito returns JWT tokens
3. Identity Pool exchanges JWT for temporary AWS credentials
4. Client uses AWS SDK with credentials to invoke agent
5. AgentCore Runtime validates credentials automatically

**No manual authentication code required** - the `BedrockAgentCoreApp` handles all authentication concerns.

## Rate Limiting

### How It Works

Rate limiting is enforced at the AgentCore Runtime level using DynamoDB:

- **Global Limit**: 10 queries per minute across all users
- **Per-User Tracking**: Each user's queries tracked separately
- **Automatic Reset**: Limits reset after 60 seconds
- **DynamoDB TTL**: Old rate limit records automatically cleaned up

### Configuration

Rate limiting is configured in `src/config.py`:

```python
GLOBAL_RATE_LIMIT: int = 10  # queries per minute
RATE_LIMIT_WINDOW: int = 60  # seconds
```

### Error Response

When rate limit is exceeded:

```json
{
  "error": "rate_limit_exceeded",
  "message": "Rate limit exceeded. You have used 10/10 queries in the last 60 seconds.",
  "retry_after": 45
}
```

## Development

### Local Testing

#### Quick Tests

```bash
# From project root

# 1. Simple verification test
uv run python agentcore/test_simple.py

# 2. Full agent test with predictions
uv run python agentcore/test_agent_locally.py

# 3. Run app.py directly (starts AgentCore server)
uv run python agentcore/app.py
```

#### Package Verification

```bash
# Verify bedrock-agentcore
uv run python -c "from bedrock_agentcore import BedrockAgentCoreApp; print('✅ OK')"

# Verify starter toolkit
uv run python -c "from bedrock_agentcore_starter_toolkit import Runtime; print('✅ OK')"

# Verify strands
uv run python -c "from strands import Agent; print('✅ OK')"
```

### Import Strategy

#### How Imports Work

**Local Development:**
```
project/
├── src/
│   ├── soccer_agent.py
│   └── config.py
└── agentcore/
    └── app.py  # Looks for ../src/
```

**Docker Container:**
```
/app/
├── app.py
└── src/
    ├── soccer_agent.py
    └── config.py  # Looks for ./src/
```

#### Path Resolution in app.py

The app automatically detects the correct path:

```python
# Try Docker path first (/app/src/), then local path (../src/)
app_dir = os.path.dirname(__file__)
src_path_docker = os.path.join(app_dir, "src")
src_path_local = os.path.join(app_dir, "..", "src")

if os.path.exists(src_path_docker):
    sys.path.insert(0, src_path_docker)
elif os.path.exists(src_path_local):
    sys.path.insert(0, os.path.abspath(src_path_local))
```

**Why this works:**
- ✅ Works locally from project root
- ✅ Works in Docker container
- ✅ No environment variables needed
- ✅ Automatic detection

### Testing Workflow

#### 1. Unit Tests

```bash
uv run pytest tests/test_soccer_agent.py -v
```

#### 2. Integration Test

```bash
# Test the agent with real queries
uv run python agentcore/test_agent_locally.py
```

Expected output:
```
🧪 Testing Soccer Analytics Agent Locally
✅ Imports successful
✅ Agent created with claude LLM
✅ Result: [Prediction with probabilities]
✅ Agent test successful!
```

#### 3. Docker Test

```bash
# Build
docker build -f agentcore/Dockerfile -t soccer-agent .

# Run
docker run -p 8080:8080 \
  -e AWS_REGION=us-east-1 \
  -e AWS_ACCESS_KEY_ID=$AWS_ACCESS_KEY_ID \
  -e AWS_SECRET_ACCESS_KEY=$AWS_SECRET_ACCESS_KEY \
  -e AWS_SESSION_TOKEN=$AWS_SESSION_TOKEN \
  soccer-agent
```

### Development Best Practices

1. **Always test locally first** before deploying
2. **Use `uv run`** to ensure correct environment
3. **Run from project root** for consistency
4. **Check AWS SSO** before testing
5. **Use test scripts** rather than running app.py directly

## Environment Variables

- `PORT`: HTTP port (default: 8080)
- `AWS_REGION`: AWS region (default: us-east-1)
- `ENVIRONMENT`: Environment mode (development/production)
- `BUDGET_LIMIT`: Monthly budget limit in USD
- `RATE_LIMIT`: Global rate limit (queries per minute)
- `EMERGENCY_STOP`: Emergency stop flag (true/false)

## Important Files

- `agent_details.json` - Auto-generated during deployment (contains account-specific ARNs, not committed to git)
- `agent_details.json.template` - Template showing the structure
- `.bedrock_agentcore.yaml` - AgentCore configuration (auto-generated, not committed to git)

## See Also

- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Complete deployment guide with IAM permissions and cleanup
- **[SECURITY.md](SECURITY.md)** - Security best practices and checklist
- **[FAQ.md](FAQ.md)** - Frequently asked questions and troubleshooting

## References

- [AWS Bedrock AgentCore Documentation](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/)
- [Strands Framework](https://github.com/strands-ai/strands)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [Official SDK](https://github.com/aws/bedrock-agentcore-sdk-python)
- [Starter Toolkit](https://github.com/aws/bedrock-agentcore-starter-toolkit)
- [Samples](https://github.com/awslabs/amazon-bedrock-agentcore-samples)
