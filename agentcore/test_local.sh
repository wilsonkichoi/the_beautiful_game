#!/bin/bash
# Local testing script for AgentCore Docker container
# Tests the container build and basic functionality

set -e  # Exit on error

echo "🏗️  Building Docker image..."
docker build -f agentcore/Dockerfile -t soccer-agent:test .

echo ""
echo "✅ Build successful!"
echo ""
echo "🔍 Image details:"
docker images soccer-agent:test

echo ""
echo "🚀 Starting container..."
docker run -d \
    --name soccer-agent-test \
    -p 8080:8080 \
    -e AWS_REGION=us-east-1 \
    -e ENVIRONMENT=development \
    soccer-agent:test

echo ""
echo "⏳ Waiting for container to be ready..."
sleep 5

echo ""
echo "🏥 Testing health endpoint..."
curl -f http://localhost:8080/health || {
    echo "❌ Health check failed!"
    docker logs soccer-agent-test
    docker stop soccer-agent-test
    docker rm soccer-agent-test
    exit 1
}

echo ""
echo "📊 Testing status endpoint..."
curl -f http://localhost:8080/status || {
    echo "⚠️  Status endpoint failed (expected if no AWS credentials)"
}

echo ""
echo "📋 Container logs:"
docker logs soccer-agent-test

echo ""
echo "🧹 Cleaning up..."
docker stop soccer-agent-test
docker rm soccer-agent-test

echo ""
echo "✅ All tests passed!"
echo ""
echo "To run the container manually:"
echo "  docker run -p 8080:8080 -e AWS_REGION=us-east-1 soccer-agent:test"
