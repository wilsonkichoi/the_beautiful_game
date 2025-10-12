#!/bin/bash
# Test script for AgentCore Runtime using AWS SDK
# This script demonstrates how to invoke the agent after deployment

set -e

echo "🧪 Testing Soccer Analytics AgentCore Runtime"
echo "=============================================="
echo ""

echo "Note: The AgentCore Runtime uses the official AWS Bedrock AgentCore SDK."
echo "Local testing requires deployment to AWS or using the bedrock-agentcore-starter-toolkit."
echo ""

echo "To test the deployed agent:"
echo ""
echo "1. Deploy the agent using CDK (task 6.2)"
echo "2. Use boto3 to invoke the agent:"
echo ""
echo "```python"
echo "import boto3"
echo ""
echo "client = boto3.client('bedrock-agentcore-runtime', region_name='us-east-1')"
echo ""
echo "response = client.invoke_agent("
echo "    agentId='<agent-id>',"
echo "    agentAliasId='<alias-id>',"
echo "    sessionId='<session-id>',"
echo "    inputText='predict next LBFC game'"
echo ")"
echo ""
echo "print(response['completion'])"
echo "```"
echo ""
echo "3. Or use the bedrock-agentcore-starter-toolkit for local testing:"
echo ""
echo "```bash"
echo "pip install bedrock-agentcore-starter-toolkit"
echo "# See: https://github.com/aws/bedrock-agentcore-starter-toolkit"
echo "```"
echo ""
echo "For more information, see:"
echo "- https://github.com/aws/bedrock-agentcore-sdk-python"
echo "- https://github.com/awslabs/amazon-bedrock-agentcore-samples"
