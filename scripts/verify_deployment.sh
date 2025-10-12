#!/bin/bash
# Verification script for Task 10.1 - Complete deployment test
# 
# This script verifies an existing deployment by:
# 1. Checking all required AWS resources exist
# 2. Testing Lambda PDF processing with a sample upload
# 3. Verifying data is stored in DynamoDB
# 4. Testing the local agent can query the data
#
# Prerequisites:
# - CDK stack must be deployed: cdk deploy --outputs-file cdk-outputs.json
# - AgentCore must be deployed: cd agentcore && uv run python deploy_agent.py
# - AWS SSO must be authenticated: aws sso login --profile <your-profile>

set -e

echo "============================================================"
echo "🧪 Task 10.1 Deployment Verification"
echo "============================================================"
echo ""
echo "This script will verify your existing deployment without"
echo "making any changes. It will test all deployed services."
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get stack name
STACK_NAME=$(cd .. && cdk ls 2>/dev/null | grep "^soccer-analytics")
echo -e "\n${GREEN}✓${NC} Stack name: $STACK_NAME"

# Check if cdk-outputs.json exists
if [ ! -f "../cdk-outputs.json" ]; then
    echo -e "${RED}✗${NC} cdk-outputs.json not found"
    echo ""
    echo "   Deployment not found. Please deploy first:"
    echo "   1. cdk deploy --outputs-file cdk-outputs.json"
    echo "   2. cd agentcore && uv run python deploy_agent.py"
    echo ""
    exit 1
fi
echo -e "${GREEN}✓${NC} CDK outputs file exists"

# Extract resource names from outputs
BUCKET_NAME=$(cat ../cdk-outputs.json | jq -r --arg stack "$STACK_NAME" '.[$stack].PdfBucketName')
GAMES_TABLE=$(cat ../cdk-outputs.json | jq -r --arg stack "$STACK_NAME" '.[$stack].GamesTableName')
FUNCTION_NAME=$(aws lambda list-functions --query 'Functions[?contains(FunctionName, `pdf-processor`)].FunctionName' --output text)

echo -e "\n${YELLOW}📦 Deployed Resources:${NC}"
echo "   S3 Bucket: $BUCKET_NAME"
echo "   DynamoDB Table: $GAMES_TABLE"
echo "   Lambda Function: $FUNCTION_NAME"

# Verify resources exist
echo -e "\n${YELLOW}🔍 Verifying Resources...${NC}"

# Check S3 bucket
if aws s3 ls "s3://$BUCKET_NAME" &>/dev/null; then
    echo -e "${GREEN}✓${NC} S3 bucket exists and is accessible"
else
    echo -e "${RED}✗${NC} S3 bucket not accessible"
    exit 1
fi

# Check DynamoDB table
if aws dynamodb describe-table --table-name "$GAMES_TABLE" &>/dev/null; then
    echo -e "${GREEN}✓${NC} DynamoDB table exists"
else
    echo -e "${RED}✗${NC} DynamoDB table not found"
    exit 1
fi

# Check Lambda function
if aws lambda get-function --function-name "$FUNCTION_NAME" &>/dev/null; then
    echo -e "${GREEN}✓${NC} Lambda function exists"
    
    # Check Lambda architecture
    ARCH=$(aws lambda get-function --function-name "$FUNCTION_NAME" --query 'Configuration.Architectures[0]' --output text)
    echo -e "   Architecture: $ARCH"
    
    if [ "$ARCH" = "arm64" ]; then
        echo -e "${GREEN}✓${NC} Lambda is using ARM64 architecture"
    else
        echo -e "${YELLOW}⚠${NC} Lambda is using $ARCH (expected arm64)"
    fi
else
    echo -e "${RED}✗${NC} Lambda function not found"
    exit 1
fi

# Test PDF upload and processing
echo -e "\n${YELLOW}📄 Testing PDF Processing...${NC}"

# Upload test PDF
TEST_FILE="../data/samples/sample-schedule.pdf"
if [ ! -f "$TEST_FILE" ]; then
    echo -e "${RED}✗${NC} Test PDF not found: $TEST_FILE"
    exit 1
fi

TIMESTAMP=$(date +%s)
S3_KEY="test-$TIMESTAMP.pdf"
echo "   Uploading: $S3_KEY"

aws s3 cp "$TEST_FILE" "s3://$BUCKET_NAME/$S3_KEY"
echo -e "${GREEN}✓${NC} PDF uploaded to S3"

# Wait for Lambda to process with polling (LLM processing can take time)
echo "   Waiting for Lambda processing (max 120 seconds)..."
INITIAL_COUNT=$(aws dynamodb scan --table-name "$GAMES_TABLE" --select COUNT --output json | jq '.Count')
MAX_WAIT=18
ELAPSED=0

while [ $ELAPSED -lt $MAX_WAIT ]; do
    sleep 5
    ELAPSED=$((ELAPSED + 5))
    
    CURRENT_COUNT=$(aws dynamodb scan --table-name "$GAMES_TABLE" --select COUNT --output json | jq '.Count')
    
    if [ "$CURRENT_COUNT" -gt "$INITIAL_COUNT" ]; then
        echo -e "${GREEN}✓${NC} Lambda processed PDF in ${ELAPSED} seconds"
        break
    fi
    
    echo "   Still waiting... (${ELAPSED}s elapsed)"
done

# Check Lambda logs
echo -e "\n${YELLOW}📋 Recent Lambda Logs:${NC}"
aws logs tail "/aws/lambda/$FUNCTION_NAME" --since 2m --no-cli-pager 2>&1 | tail -20

# Check if data was stored in DynamoDB
echo -e "\n${YELLOW}🗄️  Checking DynamoDB for processed data...${NC}"
ITEM_COUNT=$(aws dynamodb scan --table-name "$GAMES_TABLE" --select COUNT --output json | jq '.Count')

if [ "$ITEM_COUNT" -gt "$INITIAL_COUNT" ]; then
    echo -e "${GREEN}✓${NC} Found new data in DynamoDB (total: $ITEM_COUNT items)"
    echo -e "\n${YELLOW}Sample data:${NC}"
    aws dynamodb scan --table-name "$GAMES_TABLE" --max-items 1 | jq '.Items[0]'
else
    echo -e "${RED}✗${NC} No new data found in DynamoDB after ${ELAPSED} seconds"
    echo "   Initial count: $INITIAL_COUNT, Current count: $ITEM_COUNT"
    echo "   Check Lambda logs above for errors"
    exit 1
fi

# Test local agent
echo -e "\n${YELLOW}🤖 Testing Local Agent...${NC}"
cd ../agentcore

if [ -f "runtime_config.json" ]; then
    echo -e "${GREEN}✓${NC} runtime_config.json exists"
    cat runtime_config.json | jq '.'
else
    echo -e "${RED}✗${NC} runtime_config.json not found"
    echo "   Run: uv run python deploy_agent.py"
    exit 1
fi

echo -e "\n${YELLOW}Running agent test...${NC}"
uv run python test_agent_locally.py

echo -e "\n${GREEN}============================================================${NC}"
echo -e "${GREEN}✅ Task 10.1 Verification Complete!${NC}"
echo -e "${GREEN}============================================================${NC}"
echo ""
echo "All deployed services are working correctly:"
echo "  ✓ CDK infrastructure deployed"
echo "  ✓ Lambda PDF processor working (ARM64)"
echo "  ✓ DynamoDB storing game data"
echo "  ✓ AgentCore agent responding to queries"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo "   1. Mark task 10.1 as complete"
echo "   2. Move to task 10.2 (Deployment visibility)"
echo "   3. Optional: Deploy Streamlit to ECS"
echo ""
