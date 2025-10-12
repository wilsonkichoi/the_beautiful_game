#!/bin/bash
# Complete cleanup script for Soccer Analytics deployment
# Removes ALL resources including leftovers from AgentCore, ECS, and CDK

set -e

echo "============================================================"
echo "🧹 Complete Cleanup - Soccer Analytics"
echo "============================================================"
echo ""
echo "This will delete ALL resources including:"
echo "  - ECS clusters and services"
echo "  - AgentCore runtime and CodeBuild"
echo "  - CDK stack (Lambda, DynamoDB, S3, Cognito)"
echo "  - ECR repositories"
echo "  - CloudWatch log groups"
echo "  - Leftover helper resources"
echo ""
echo "⚠️  WARNING: This is irreversible!"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Confirm
read -p "Are you sure you want to delete EVERYTHING? (type 'yes' to confirm): " CONFIRM
if [ "$CONFIRM" != "yes" ]; then
    echo -e "${RED}✗${NC} Cleanup cancelled"
    exit 0
fi

echo ""
echo -e "${YELLOW}Starting cleanup...${NC}"
echo ""

# Get stack name for resource identification
STACK_NAME=$(cd .. && cdk ls 2>/dev/null | grep "^soccer-analytics" || echo "")
if [ -z "$STACK_NAME" ]; then
    echo -e "${YELLOW}⚠${NC} Could not determine stack name, using pattern matching"
    STACK_NAME="soccer-analytics"
fi

# ============================================================
# 1. Clean up ECS (if deployed)
# ============================================================
echo -e "${YELLOW}1. Cleaning up ECS resources...${NC}"

CLUSTER_NAME=$(aws ecs list-clusters --query 'clusterArns[?contains(@, `soccer-analytics`)]' --output text 2>/dev/null | awk -F'/' '{print $2}')

if [ ! -z "$CLUSTER_NAME" ]; then
    echo "   Found ECS cluster: $CLUSTER_NAME"
    
    # Delete services
    aws ecs list-services --cluster $CLUSTER_NAME --query 'serviceArns[]' --output text 2>/dev/null | tr '\t' '\n' | while read -r SERVICE_ARN; do
        if [ ! -z "$SERVICE_ARN" ]; then
            SERVICE_NAME=$(echo $SERVICE_ARN | awk -F'/' '{print $3}')
            echo "   Deleting service: $SERVICE_NAME"
            aws ecs delete-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --force 2>/dev/null || true
        fi
    done
    
    # Wait for services to delete
    sleep 10
    
    # Delete cluster
    echo "   Deleting cluster: $CLUSTER_NAME"
    aws ecs delete-cluster --cluster $CLUSTER_NAME 2>/dev/null || true
    echo -e "${GREEN}✓${NC} ECS cleaned up"
else
    echo -e "${GREEN}✓${NC} No ECS resources found"
fi

# ============================================================
# 2. Clean up AgentCore
# ============================================================
echo -e "\n${YELLOW}2. Cleaning up AgentCore resources...${NC}"

if [ -f "../agentcore/cleanup_agent.py" ]; then
    cd ../agentcore
    uv run python cleanup_agent.py
 
    # Delete CodeBuild project
    aws codebuild delete-project --name bedrock-agentcore-soccer_analytics_agent-builder 2>/dev/null && \
        echo "   ✓ Deleted CodeBuild project" || true
    
    # Delete CodeBuild S3 bucket
    CODEBUILD_BUCKET="bedrock-agentcore-codebuild-sources-$(aws sts get-caller-identity --query Account --output text)-us-east-1"
    aws s3 rb "s3://$CODEBUILD_BUCKET" --force 2>/dev/null && \
        echo "   ✓ Deleted CodeBuild S3 bucket" || true
    
    cd ../scripts
    echo -e "${GREEN}✓${NC} AgentCore cleaned up"
else
    echo -e "${YELLOW}⚠${NC} AgentCore cleanup script not found"
fi

# ============================================================
# 3. Clean up CDK Stack (last, as AgentCore depends on it)
# ============================================================
echo -e "\n${YELLOW}3. Cleaning up CDK stack...${NC}"

cd ..
cdk destroy $STACK_NAME 2>/dev/null && echo -e "${GREEN}✓${NC} CDK stack destroyed" || echo -e "${YELLOW}⚠${NC} CDK stack already destroyed"
cd scripts

# ============================================================
# 4. Clean up ECR repositories
# ============================================================
echo -e "\n${YELLOW}4. Cleaning up ECR repositories...${NC}"

# Streamlit ECR
aws ecr describe-repositories --query 'repositories[?contains(repositoryName, `soccer-analytics`)].repositoryName' --output text 2>/dev/null | tr '\t' '\n' | while read -r REPO; do
    if [ ! -z "$REPO" ]; then
        echo "   Deleting ECR repository: $REPO"
        aws ecr delete-repository --repository-name $REPO --force 2>/dev/null && \
            echo -e "${GREEN}✓${NC} Deleted $REPO" || true
    fi
done

# AgentCore ECR
aws ecr delete-repository --repository-name bedrock-agentcore-soccer_analytics_agent --force 2>/dev/null && \
    echo -e "${GREEN}✓${NC} Deleted AgentCore ECR repository" || true

# ============================================================
# 5. Clean up CloudWatch Log Groups
# ============================================================
echo -e "\n${YELLOW}5. Cleaning up CloudWatch log groups...${NC}"

# Get all soccer-analytics related log groups (including CDK helper Lambdas)
aws logs describe-log-groups --query 'logGroups[?contains(logGroupName, `soccer-analytics`) || contains(logGroupName, `soccer_analytics`)].logGroupName' --output text 2>/dev/null | tr '\t' '\n' | while read -r LOG_GROUP; do
    if [ ! -z "$LOG_GROUP" ]; then
        echo "   Deleting log group: $LOG_GROUP"
        aws logs delete-log-group --log-group-name "$LOG_GROUP" 2>/dev/null && \
            echo -e "${GREEN}✓${NC} Deleted $LOG_GROUP" || true
    fi
done


# ============================================================
# 6. Clean up local files
# ============================================================
echo -e "\n${YELLOW}6. Cleaning up local files...${NC}"

rm -f cdk-outputs.json && echo "   ✓ Deleted cdk-outputs.json" || true
rm -f agentcore/agent_details.json && echo "   ✓ Deleted agent_details.json" || true
rm -f agentcore/runtime_config.json && echo "   ✓ Deleted runtime_config.json" || true
rm -f agentcore/.bedrock_agentcore.yaml && echo "   ✓ Deleted .bedrock_agentcore.yaml" || true

# ============================================================
# 7. Verification
# ============================================================
echo -e "\n${YELLOW}7. Verifying cleanup...${NC}"

# Check for remaining resources
REMAINING_ECRS=$(aws ecr describe-repositories --query 'repositories[?contains(repositoryName, `soccer-analytics`) || contains(repositoryName, `soccer_analytics`)].repositoryName' --output text 2>/dev/null | wc -l)
REMAINING_LOGS=$(aws logs describe-log-groups --query 'logGroups[?contains(logGroupName, `soccer-analytics`) || contains(logGroupName, `soccer_analytics`)].logGroupName' --output text 2>/dev/null | wc -l)
REMAINING_ECS=$(aws ecs list-clusters --query 'clusterArns[?contains(@, `soccer-analytics`)]' --output text 2>/dev/null | wc -l)

echo ""
if [ "$REMAINING_ECRS" -eq 0 ] && [ "$REMAINING_LOGS" -eq 0 ] && [ "$REMAINING_ECS" -eq 0 ]; then
    echo -e "${GREEN}============================================================${NC}"
    echo -e "${GREEN}✅ Cleanup Complete!${NC}"
    echo -e "${GREEN}============================================================${NC}"
    echo ""
    echo "All resources have been deleted."
else
    echo -e "${YELLOW}============================================================${NC}"
    echo -e "${YELLOW}⚠️  Cleanup Mostly Complete${NC}"
    echo -e "${YELLOW}============================================================${NC}"
    echo ""
    echo "Some resources may still exist:"
    [ "$REMAINING_ECRS" -gt 0 ] && echo "  - ECR repositories: $REMAINING_ECRS"
    [ "$REMAINING_LOGS" -gt 0 ] && echo "  - Log groups: $REMAINING_LOGS"
    [ "$REMAINING_ECS" -gt 0 ] && echo "  - ECS clusters: $REMAINING_ECS"
    echo ""
    echo "These may be AWS-managed resources or require manual deletion."
fi

echo ""
echo "Note: AWS Observability log groups (/aws/application-signals/data, aws/spans)"
echo "are AWS-managed and can be safely ignored."
echo ""
