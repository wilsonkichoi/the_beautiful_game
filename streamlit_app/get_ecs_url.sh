#!/bin/bash
# Get the public URL for the ECS Streamlit app
# Task 10.1: Simplified naming with account ID suffix

# Get AWS account ID and use last 8 digits
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ACCOUNT_SUFFIX=${ACCOUNT_ID: -8}

CLUSTER_NAME="soccer-analytics-${ACCOUNT_SUFFIX}-cluster"
SERVICE_NAME="soccer-analytics-${ACCOUNT_SUFFIX}"

echo "🔍 Finding ECS service URL..."
echo ""

# Check if service exists
SERVICE_ARN=$(aws ecs list-services --cluster "$CLUSTER_NAME" --query "serviceArns[0]" --output text 2>/dev/null)

if [ -z "$SERVICE_ARN" ] || [ "$SERVICE_ARN" == "None" ]; then
    echo "❌ Service not found"
    echo "   Cluster: $CLUSTER_NAME"
    echo "   Service: $SERVICE_NAME"
    echo ""
    echo "Deploy first: uv run python streamlit_app/deploy_ecs.py"
    exit 1
fi

# Get service status
SERVICE_STATUS=$(aws ecs describe-services --cluster "$CLUSTER_NAME" --services "$SERVICE_NAME" --query 'services[0].[status,runningCount,desiredCount]' --output text)
STATUS=$(echo "$SERVICE_STATUS" | awk '{print $1}')
RUNNING=$(echo "$SERVICE_STATUS" | awk '{print $2}')
DESIRED=$(echo "$SERVICE_STATUS" | awk '{print $3}')

echo "📊 Service Status:"
echo "   Status: $STATUS"
echo "   Running Tasks: $RUNNING / $DESIRED"
echo ""

if [ "$RUNNING" -eq 0 ]; then
    echo "⚠️  No tasks running"
    if [ "$DESIRED" -eq 0 ]; then
        echo "   Service is paused. Resume with:"
        echo "   aws ecs update-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --desired-count 1"
    else
        echo "   Tasks are starting... wait a moment and try again"
    fi
    exit 0
fi

# Get task ARN
TASK_ARN=$(aws ecs list-tasks --cluster "$CLUSTER_NAME" --service-name "$SERVICE_NAME" --desired-status RUNNING --query 'taskArns[0]' --output text)

if [ -z "$TASK_ARN" ] || [ "$TASK_ARN" == "None" ]; then
    echo "❌ No running tasks found"
    exit 1
fi

# Get network interface ID
ENI_ID=$(aws ecs describe-tasks --cluster "$CLUSTER_NAME" --tasks "$TASK_ARN" --query 'tasks[0].attachments[0].details[?name==`networkInterfaceId`].value' --output text)

if [ -z "$ENI_ID" ]; then
    echo "❌ Could not find network interface"
    exit 1
fi

# Get public IP
PUBLIC_IP=$(aws ec2 describe-network-interfaces --network-interface-ids "$ENI_ID" --query 'NetworkInterfaces[0].Association.PublicIp' --output text)

if [ -z "$PUBLIC_IP" ] || [ "$PUBLIC_IP" == "None" ]; then
    echo "❌ No public IP assigned"
    exit 1
fi

# Success!
echo "✅ Streamlit App URL:"
echo ""
echo "   🌐 http://$PUBLIC_IP:8080"
echo ""
echo "📋 Service Details:"
echo "   Cluster: $CLUSTER_NAME"
echo "   Service: $SERVICE_NAME"
echo "   Task: ${TASK_ARN##*/}"
echo ""
echo "⏸️  To pause (stop charges):"
echo "   aws ecs update-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --desired-count 0"
echo ""
echo "▶️  To resume:"
echo "   aws ecs update-service --cluster $CLUSTER_NAME --service $SERVICE_NAME --desired-count 1"
