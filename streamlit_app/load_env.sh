#!/bin/bash
# Load environment variables from CDK outputs and AgentCore details
# Usage: source streamlit_app/load_env.sh

# Determine project root - handle both sourcing from project root and from streamlit_app/
if [ -f "cdk-outputs.json" ]; then
    # Running from project root
    PROJECT_ROOT="$(pwd)"
elif [ -f "../cdk-outputs.json" ]; then
    # Running from streamlit_app directory
    PROJECT_ROOT="$(cd .. && pwd)"
else
    # Try to find project root by looking for cdk-outputs.json
    CURRENT_DIR="$(pwd)"
    while [ "$CURRENT_DIR" != "/" ]; do
        if [ -f "$CURRENT_DIR/cdk-outputs.json" ]; then
            PROJECT_ROOT="$CURRENT_DIR"
            break
        fi
        CURRENT_DIR="$(dirname "$CURRENT_DIR")"
    done
fi

# Check if we found the project root
if [ -z "$PROJECT_ROOT" ] || [ ! -f "$PROJECT_ROOT/cdk-outputs.json" ]; then
    echo "❌ Error: cdk-outputs.json not found"
    echo "   Current directory: $(pwd)"
    echo "   Looking for: cdk-outputs.json"
    echo ""
    echo "Run: cdk deploy --all --outputs-file cdk-outputs.json"
    return 1
fi

# Check if agentcore/agent_details.json exists
if [ ! -f "$PROJECT_ROOT/agentcore/agent_details.json" ]; then
    echo "❌ Error: agentcore/agent_details.json not found"
    echo "   Looking in: $PROJECT_ROOT/agentcore/agent_details.json"
    echo ""
    echo "Run: uv run python agentcore/deploy_agent.py"
    return 1
fi

# Extract values from cdk-outputs.json
export COGNITO_USER_POOL_ID=$(cat "$PROJECT_ROOT/cdk-outputs.json" | grep -o '"UserPoolId": "[^"]*"' | cut -d'"' -f4)
export COGNITO_CLIENT_ID=$(cat "$PROJECT_ROOT/cdk-outputs.json" | grep -o '"UserPoolClientId": "[^"]*"' | cut -d'"' -f4)
export COGNITO_IDENTITY_POOL_ID=$(cat "$PROJECT_ROOT/cdk-outputs.json" | grep -o '"IdentityPoolId": "[^"]*"' | cut -d'"' -f4)

# Extract Agent Runtime ARN from agentcore/agent_details.json
AGENT_ARN=$(cat "$PROJECT_ROOT/agentcore/agent_details.json" | grep -o '"arn": "[^"]*"' | cut -d'"' -f4)
# Remove /runtime-endpoint/DEFAULT if present
export AGENT_RUNTIME_ARN=$(echo "$AGENT_ARN" | sed 's|/runtime-endpoint/.*||')

export AWS_REGION="us-east-1"

# Verify all variables are set
if [ -z "$COGNITO_USER_POOL_ID" ] || [ -z "$COGNITO_CLIENT_ID" ] || [ -z "$COGNITO_IDENTITY_POOL_ID" ] || [ -z "$AGENT_RUNTIME_ARN" ]; then
    echo "❌ Error: Failed to extract all required variables"
    echo "COGNITO_USER_POOL_ID: ${COGNITO_USER_POOL_ID:-NOT SET}"
    echo "COGNITO_CLIENT_ID: ${COGNITO_CLIENT_ID:-NOT SET}"
    echo "COGNITO_IDENTITY_POOL_ID: ${COGNITO_IDENTITY_POOL_ID:-NOT SET}"
    echo "AGENT_RUNTIME_ARN: ${AGENT_RUNTIME_ARN:-NOT SET}"
    return 1
fi

# Success message
echo "✅ Environment variables loaded successfully!"
echo ""
echo "COGNITO_USER_POOL_ID=$COGNITO_USER_POOL_ID"
echo "COGNITO_CLIENT_ID=${COGNITO_CLIENT_ID:0:10}..."
echo "COGNITO_IDENTITY_POOL_ID=${COGNITO_IDENTITY_POOL_ID:0:20}..."
echo "AGENT_RUNTIME_ARN=${AGENT_RUNTIME_ARN:0:50}..."
echo "AWS_REGION=$AWS_REGION"
echo ""
echo "You can now run:"
echo "  uv run streamlit run streamlit_app/app.py"
echo "  uv run python tests/test_cognito_auth.py --username testuser --password 'TestPass123!'"
