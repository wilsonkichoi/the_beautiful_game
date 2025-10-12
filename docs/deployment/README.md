# Deployment Documentation

This directory contains comprehensive deployment documentation for the Soccer Analytics AI Agent system.

## Main Guide

📖 **[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)** - Complete deployment guide covering:
- Quick start commands
- Prerequisites and setup
- Infrastructure deployment (CDK)
- AgentCore Runtime deployment
- Streamlit UI deployment
- Testing and verification
- Cost management and optimization
- Cleanup procedures
- Troubleshooting

## Quick Start

```bash
# 1. Deploy infrastructure
cdk deploy --all --outputs-file cdk-outputs.json

# 2. Deploy AgentCore Runtime
uv run python agentcore/deploy_agent.py

# 3. Verify deployment
uv run python scripts/validate_deployment.py

# 4. Deploy Streamlit UI (optional)
uv run python streamlit_app/deploy_ecs.py
```

## Additional Resources

- **Troubleshooting**: See [../guides/troubleshooting.md](../guides/troubleshooting.md) for common issues
- **Project README**: See [../../README.md](../../README.md) for project overview

## Deployment Order

1. ✅ Infrastructure (CDK) - Core AWS resources
2. ✅ AgentCore Runtime - AI agent deployment
3. ✅ Streamlit UI (Optional) - Web interface

## Cost Estimates

- **Running 24/7**: ~$75-140/month
- **Paused (UI only)**: ~$55-115/month
- **Fully Paused**: ~$5-15/month

See the [main guide](./DEPLOYMENT_GUIDE.md#cost-management) for detailed cost breakdown and management strategies.
