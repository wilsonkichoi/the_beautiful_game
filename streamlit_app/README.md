# Streamlit Web Chat Interface

Mobile-responsive web application for the Soccer Analytics AI Agent. Features Cognito authentication and AgentCore Runtime integration.

## Overview

This Streamlit application provides a user-friendly chat interface for interacting with the Soccer Analytics AI Agent. It handles authentication, session management, and real-time communication with the AgentCore Runtime.

**Key Features:**
- ✅ Mobile-responsive design
- ✅ AWS Cognito authentication
- ✅ Real-time chat interface
- ✅ Message history (session-based)
- ✅ Automatic token refresh
- ✅ Loading indicators
- ✅ Error handling
- ✅ Security hardened (no exposed credentials)

## Quick Start (TL;DR)

```bash
# 1. Load environment variables
source streamlit_app/load_env.sh

# 2. Run the app
uv run streamlit run streamlit_app/app.py

# 3. Login with your credentials
# Open http://localhost:8501
```

## Prerequisites

- Python 3.12+
- uv package manager
- Deployed infrastructure (CDK)
- Deployed AgentCore Runtime
- Test user created in Cognito

## Directory Structure

```
streamlit_app/
├── app.py                      # Main Streamlit application
├── config_loader.py            # Smart configuration loading
├── load_env.sh                 # Environment variable loader
├── deploy_ecs.py               # ECS Fargate deployment script
├── get_ecs_url.sh              # Get ECS service URL
├── test_login.py               # Authentication test script
├── test_streamlit_app.py       # Structure validation tests
├── test_config.py              # Configuration test
├── Dockerfile                  # Container configuration
└── README.md                   # This file
```

## Local Development

### Step 1: Deploy Infrastructure

```bash
# Deploy CDK infrastructure
cdk deploy --all --outputs-file cdk-outputs.json

# Deploy AgentCore Runtime
uv run python agentcore/deploy_agent.py
```

### Step 2: Load Configuration

The app automatically loads configuration from multiple sources:

```bash
# Load environment variables (recommended for local testing)
source streamlit_app/load_env.sh

# Verify configuration
uv run python streamlit_app/test_config.py
```

**Configuration Priority:**
1. Environment variables (highest)
2. CDK outputs (`cdk-outputs.json`)
3. AgentCore details (`agentcore/agent_details.json`)
4. .env file (lowest)

### Step 3: Create Test User

```bash
# Get User Pool ID from CDK outputs
USER_POOL_ID=$(cat cdk-outputs.json | grep -o '"UserPoolId": "[^"]*"' | cut -d'"' -f4)

# Create test user
./scripts/create_test_user.sh $USER_POOL_ID testuser TestPass123! test@example.com
```

### Step 4: Test Authentication

```bash
# Test login works before running the app
uv run python streamlit_app/test_login.py testuser TestPass123!
```

**Expected output:**
```
✅ All tests passed!
You can now login to the Streamlit app
```

### Step 5: Run the App

```bash
# From project root
uv run streamlit run streamlit_app/app.py

# Or from streamlit_app directory
cd streamlit_app
uv run streamlit run app.py
```

Open http://localhost:8501 and login with your credentials.

## Configuration

### Required Environment Variables

```bash
COGNITO_USER_POOL_ID=us-east-1_XXXXXXXXX
COGNITO_CLIENT_ID=XXXXXXXXXXXXXXXXXXXXXXXXXX
COGNITO_IDENTITY_POOL_ID=us-east-1:XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX
AGENT_RUNTIME_ARN=arn:aws:bedrock-agentcore:us-east-1:...:runtime/...
AWS_REGION=us-east-1
```

### Loading Configuration

**Option 1: Automatic (Recommended)**
```bash
source streamlit_app/load_env.sh
```

**Option 2: Manual .env File**
```bash
cp ../.env.example .env
# Edit .env with your values
```

**Option 3: Direct Export**
```bash
export COGNITO_USER_POOL_ID=...
export COGNITO_CLIENT_ID=...
export COGNITO_IDENTITY_POOL_ID=...
export AGENT_RUNTIME_ARN=...
```

## Deployment Options

### Option A: Local Development (Free)

```bash
cd streamlit_app
source load_env.sh
uv run streamlit run app.py
```

**Best for:** POC, demos, development

### Option B: AWS ECS Fargate (Recommended for Production)

**Why ECS Fargate?**
- ✅ **Native WebSocket support** - Required for Streamlit's real-time interactivity
- ✅ **Easy pause/resume** - Set desired count to 0 to stop charges, 1 to resume
- ✅ **Full control** - Complete control over networking, scaling, and configuration
- ✅ **Production-ready** - Auto-scaling, health checks, and monitoring built-in
- ✅ **Cost-effective** - Pay only when running, $0 when paused

**Cost Estimate:**
- **Running:** ~$15-20/month (1 vCPU, 2GB RAM, 24/7)
- **Paused:** $0/month (desired count = 0)
- **Typical usage:** ~$5-10/month (running only during testing)

**Deploy:**
```bash
uv run python streamlit_app/deploy_ecs.py
```

**Get the public URL:**
```bash
./streamlit_app/get_ecs_url.sh
```

**Pause (stop charges):**
```bash
uv run python streamlit_app/deploy_ecs.py --pause
# Or manually:
aws ecs update-service --cluster soccer-analytics-dev-<username>-cluster \
  --service soccer-analytics-dev-<username> --desired-count 0
```

**Resume:**
```bash
uv run python streamlit_app/deploy_ecs.py --resume
# Or manually:
aws ecs update-service --cluster soccer-analytics-dev-<username>-cluster \
  --service soccer-analytics-dev-<username> --desired-count 1
```

**Cleanup:**
```bash
# Delete service
aws ecs delete-service --cluster soccer-analytics-dev-<username>-cluster \
  --service soccer-analytics-dev-<username> --force

# Delete cluster
aws ecs delete-cluster --cluster soccer-analytics-dev-<username>-cluster
```

**Architecture:**
```
Internet → ALB → ECS Fargate Task (Streamlit) → Cognito + Bedrock
```

- **ALB:** Application Load Balancer for HTTP/WebSocket traffic
- **ECS Task:** Containerized Streamlit app with 1 vCPU, 2GB RAM
- **IAM Role:** Task role with permissions for Cognito and Bedrock
- **CloudWatch:** Logs for debugging and monitoring

### Why Not App Runner?

AWS App Runner was initially considered but **does not support WebSockets**, which are required for Streamlit's real-time interactivity. While you can add CloudFront in front of App Runner to enable WebSockets, this adds complexity and cost. ECS Fargate provides native WebSocket support out of the box.

## Usage Guide

### Logging In

1. Open the Streamlit app in your browser
2. Enter your username and password
3. Click "Login"

### Understanding the Interface

**Header Section:**
- **Title**: "⚽ Soccer Analytics AI"
- **Logout Button**: Click to end your session
- **User Info**: Shows your username

### Asking Questions

**Sample Queries:**

**Game Predictions:**
```
predict next LBFC game
```

**Team Analysis:**
```
How has FC Premier performed this season?
```

**Post-Game Analysis:**
```
Analyze the recent Culture FC vs LBFC game result
```

**Upcoming Matches:**
```
Show me upcoming matches for this weekend
```

**Head-to-Head Comparison:**
```
Compare Culture FC and LBFC head-to-head record
```

### Understanding Responses

When you ask for a game prediction, the response will include:

1. **Match Date**: One-sentence identification of the upcoming match
2. **Team Summaries**: Two sentences for each team covering:
   - Recent form (wins/losses/draws)
   - Offensive and defensive statistics
   - Performance against relevant opponents
3. **Prediction**: Bulleted list with percentages:
   - Win probability for each team
   - Draw probability
   - Based solely on provided game data

### Rate Limiting

**How It Works:**
- **Limit**: 10 queries per minute per user
- **Automatic Enforcement**: Rate limits are checked automatically by the system
- **Automatic Reset**: Limit resets after 60 seconds
- **Transparent**: You'll only see rate limit messages if you exceed the limit

**What Happens When Limit Is Reached:**

If you exceed the rate limit, you'll see a clear error message:
```
⏱️ Rate Limit Exceeded

Rate limit exceeded. You have used 10/10 queries in the last 60 seconds.
Please wait 45 seconds before trying again.

💡 Tip: Rate limits help ensure fair usage for all users.
```

**Tips for Managing Rate Limits:**
1. **Plan Your Queries**: Think about what you want to ask before submitting
2. **Be Specific**: More specific questions get better answers
3. **Wait Between Queries**: Give the system time to process
4. **Pace Yourself**: Avoid rapid-fire queries

### Best Practices

**Writing Effective Queries:**

**DO:**
- ✅ Be specific about teams and matches
- ✅ Use team names as they appear in the schedule
- ✅ Ask one question at a time
- ✅ Include context (e.g., "next game", "recent performance")

**DON'T:**
- ❌ Ask multiple unrelated questions in one query
- ❌ Use abbreviations the system might not recognize
- ❌ Request information not in the game data
- ❌ Make rapid-fire queries (respect rate limits)

## Testing

### Configuration Test
```bash
uv run python streamlit_app/test_config.py
```

### Authentication Test
```bash
uv run python streamlit_app/test_login.py <username> <password>
```

### Structure Test
```bash
uv run python streamlit_app/test_streamlit_app.py
```

For comprehensive testing guide, see [Testing Guide](../docs/guides/testing.md)

## Architecture

```
User Browser
    ↓
Streamlit App (Local or ECS Fargate)
    ↓
Cognito Authentication
    ↓
Temporary AWS Credentials
    ↓
AgentCore Runtime
    ↓
AI Agent Response
```

## Security

- ✅ No hardcoded credentials
- ✅ All sensitive data in environment variables
- ✅ Temporary AWS credentials (1-hour expiration)
- ✅ Automatic token refresh
- ✅ Session isolation per user
- ✅ Hidden Streamlit branding and menu
- ✅ No configuration exposed to users

## Development Workflow

```bash
# 1. Make changes to app.py
# 2. Test locally
uv run streamlit run streamlit_app/app.py

# 3. Verify no errors
uv run python streamlit_app/test_streamlit_app.py

# 4. Check security
# - No credentials in code
# - No debug logging
# - No exposed configuration

# 5. Commit changes
git add streamlit_app/
git commit -m "Update Streamlit app"
```

## Common Issues

For troubleshooting common issues, see [Troubleshooting Guide](../docs/guides/troubleshooting.md)

**Quick Fixes:**

### "User not found" Error

```bash
# 1. Load environment variables
source streamlit_app/load_env.sh

# 2. Create user if needed
USER_POOL_ID=$(cat cdk-outputs.json | grep -o '"UserPoolId": "[^"]*"' | cut -d'"' -f4)
./scripts/create_test_user.sh $USER_POOL_ID testuser TestPass123! test@example.com

# 3. Test authentication
uv run python streamlit_app/test_login.py testuser TestPass123!
```

### Missing Configuration

```bash
# Verify files exist
ls -la cdk-outputs.json
ls -la agentcore/agent_details.json

# Re-deploy if missing
cdk deploy --all --outputs-file cdk-outputs.json
uv run python agentcore/deploy_agent.py
```

### Session Expired

This is normal after 1 hour. Just login again.

## Related Documentation

- **[Testing Guide](../docs/guides/testing.md)** - Comprehensive testing guide
- **[Troubleshooting Guide](../docs/guides/troubleshooting.md)** - Detailed troubleshooting
- **[Cognito Authentication](../docs/cognito_authentication.md)** - Cognito setup

## Support

**Common Commands:**
```bash
# Load environment variables
source streamlit_app/load_env.sh

# Test configuration
uv run python streamlit_app/test_config.py

# Test authentication
uv run python streamlit_app/test_login.py <username> <password>

# Run app
uv run streamlit run streamlit_app/app.py

# Create user
./scripts/create_test_user.sh $USER_POOL_ID <username> <password> <email>

# List users
aws cognito-idp list-users --user-pool-id $USER_POOL_ID
```

**Troubleshooting:**
- See [Troubleshooting Guide](../docs/guides/troubleshooting.md) for detailed solutions
- Check CloudWatch Logs for AgentCore Runtime errors
- Verify AWS credentials with `aws sts get-caller-identity`

## Next Steps

- **Task 9.2**: Integrate additional AgentCore features ✅
- **Task 9.3**: Deployment automation (Local + ECS Fargate) ✅

## License

Part of the Soccer Analytics AI Agent project.
