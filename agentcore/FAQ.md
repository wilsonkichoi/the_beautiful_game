# Frequently Asked Questions

## Q1: How does `agentcore_runtime.configure()` know to import Python modules from the parent directory?

### Answer

**It doesn't use our Dockerfile!** The starter toolkit creates its own Dockerfile automatically.

When you call:
```python
agentcore_runtime.configure(
    entrypoint="app.py",
    requirements_file="requirements.txt",
    ...
)
```

The toolkit:
1. **Analyzes your entrypoint** (`app.py`)
2. **Detects all imports** (finds `from soccer_agent import ...`)
3. **Automatically generates a Dockerfile** that includes all dependencies
4. **Copies all necessary files** to the container

### How It Works

The starter toolkit scans your code and:
- Finds all `import` statements
- Locates the source files
- Copies them to the Docker image
- Sets up the correct Python path

**Our custom Dockerfile is NOT used** - it's only for manual Docker builds. The toolkit creates its own optimized Dockerfile.

### What Gets Included

When the toolkit sees:
```python
from soccer_agent import SoccerAnalyticsAgent
from config import Config
from data_utils import DataManager
```

It automatically:
1. Finds `src/soccer_agent.py`, `src/config.py`, `src/data_utils.py`
2. Copies them to the container
3. Sets up imports correctly
4. Includes them in the Docker image

### Our Dockerfile vs Toolkit Dockerfile

**Our Dockerfile** (`agentcore/Dockerfile`):
- For manual Docker builds
- For local testing
- For understanding the structure
- **NOT used by the toolkit**

**Toolkit's Dockerfile** (auto-generated):
- Created during `configure()`
- Optimized for AgentCore Runtime
- Includes all dependencies automatically
- **Used for deployment**

---

## Q2: How is AgentCore authentication configured? Shouldn't it be part of `agentcore_runtime.configure()`?

### Answer

**Yes, authentication IS configured in `configure()`!** We just haven't added it yet because it requires Cognito setup (Task 8.2).

### Current Implementation (No Auth)

```python
agentcore_runtime.configure(
    entrypoint="app.py",
    auto_create_execution_role=True,
    auto_create_ecr=True,
    requirements_file="requirements.txt",
    region=region,
    agent_name=agent_name,
    # No authorizer_configuration yet
)
```

**Result**: Agent is deployed but has no authentication (open access).

### With Authentication (Task 8.2)

```python
agentcore_runtime.configure(
    entrypoint="app.py",
    auto_create_execution_role=True,
    auto_create_ecr=True,
    requirements_file="requirements.txt",
    region=region,
    agent_name=agent_name,
    authorizer_configuration={
        "customJWTAuthorizer": {
            "allowedClients": [cognito_client_id],
            "discoveryUrl": cognito_discovery_url,
        }
    },
)
```

**Result**: Agent requires Cognito JWT token for access.

### Authentication Flow (When Implemented)

1. **User authenticates** with Cognito User Pool
2. **Cognito returns** JWT access token
3. **Client includes** JWT token in request
4. **AgentCore validates** token against Cognito
5. **Agent processes** request if valid

### Why Not Implemented Yet?

Authentication requires:
- Cognito User Pool (Task 8.2)
- Cognito Identity Pool (Task 8.2)
- Client ID and discovery URL
- User management setup

**Task 4.2** (current): Deploy agent infrastructure
**Task 8.2** (future): Add Cognito authentication

### Example from Official Samples

From the E2E tutorial:

```python
# Get Cognito configuration
cognito_config = {
    "client_id": "abc123...",
    "discovery_url": "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_ABC123/.well-known/openid-configuration"
}

# Configure with authentication
agentcore_runtime.configure(
    entrypoint="app.py",
    execution_role=execution_role_arn,
    auto_create_ecr=True,
    requirements_file="requirements.txt",
    region=region,
    agent_name="my_agent",
    authorizer_configuration={
        "customJWTAuthorizer": {
            "allowedClients": [cognito_config["client_id"]],
            "discoveryUrl": cognito_config["discovery_url"],
        }
    },
)
```

### When to Add Authentication

**Now (Task 4.2):**
- ✅ Deploy agent without auth
- ✅ Test basic functionality
- ✅ Verify agent works

**Later (Task 8.2):**
- Set up Cognito User Pool
- Set up Cognito Identity Pool
- Add `authorizer_configuration` to `deploy_agent.py`
- Test with authentication

---

## Q3: What about our custom Dockerfile?

### Answer

Our `agentcore/Dockerfile` serves these purposes:

1. **Documentation** - Shows what the container needs
2. **Manual builds** - For local Docker testing
3. **Reference** - Understanding the structure
4. **Backup** - If toolkit fails, we can build manually

**But for deployment, the toolkit creates its own Dockerfile automatically.**

### When to Use Our Dockerfile

- Manual Docker builds: `docker build -f agentcore/Dockerfile -t soccer-agent .`
- Local container testing
- Understanding container structure
- Debugging deployment issues

### When Toolkit Uses Its Own

- During `agentcore_runtime.configure()` - Auto-generates Dockerfile
- During `agentcore_runtime.launch()` - Builds and deploys
- Production deployment to AgentCore Runtime

---

## Summary

### Question 1: Module Imports
✅ **Toolkit auto-detects** imports from your code
✅ **Generates Dockerfile** with all dependencies
✅ **Copies source files** automatically
✅ **Our Dockerfile** is for manual builds only

### Question 2: Authentication
✅ **Configured via** `authorizer_configuration` parameter
✅ **Not implemented yet** - requires Cognito (Task 8.2)
✅ **Current deployment** has no auth (for testing)
✅ **Will be added** in Task 8.2

### Next Steps

1. **Task 4.2** (current): Deploy without auth ✅
2. **Task 8.2** (future): Add Cognito authentication
3. **Update deploy_agent.py**: Add `authorizer_configuration`

---

## Q4: Deployment fails with "AccessDenied" IAM permissions error

### Error Message

```
An error occurred (AccessDenied) when calling the GetRole operation: 
User: arn:aws:sts::ACCOUNT:assumed-role/AWSReservedSSO_DeveloperAccess_XXX/user 
is not authorized to perform: iam:GetRole on resource: role AmazonBedrockAgentCoreSDKRuntime-...
```

### Root Cause

Your AWS SSO role doesn't have the necessary IAM permissions to create or check IAM roles. The `auto_create_execution_role=True` parameter requires these IAM permissions:

- `iam:GetRole`
- `iam:CreateRole`
- `iam:AttachRolePolicy`
- `iam:PassRole`
- `iam:PutRolePolicy`

### Solution 1: Request IAM Permissions (Recommended)

Contact your AWS administrator to add these IAM permissions to your SSO role. This is the cleanest approach and allows the toolkit to manage roles automatically.

**Required IAM Policy:**
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "iam:GetRole",
        "iam:CreateRole",
        "iam:AttachRolePolicy",
        "iam:PassRole",
        "iam:PutRolePolicy"
      ],
      "Resource": "arn:aws:iam::*:role/AmazonBedrockAgentCoreSDKRuntime-*"
    }
  ]
}
```

### Solution 2: Use Pre-Created Execution Role

If you can't get IAM permissions, have your AWS admin create the execution role manually, then use it in deployment:

1. **Admin creates role** with these permissions:
   - Bedrock access (`bedrock:InvokeModel`)
   - CloudWatch Logs (`logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents`)
   - Any other services your agent needs (DynamoDB, S3, etc.)

2. **Update `deploy_agent.py`** with the role ARN:
   ```python
   execution_role_arn = "arn:aws:iam::123456789012:role/YourRoleName"
   
   agentcore_runtime.configure(
       entrypoint="app.py",
       execution_role_arn=execution_role_arn,  # Use existing role
       auto_create_ecr=True,
       requirements_file="requirements.txt",
       region=region,
       agent_name=agent_name,
   )
   ```

### Solution 3: Deploy from Admin Account

Have someone with IAM permissions run the deployment script once to create the role, then you can use it for subsequent deployments.

### Cleanup Note

The error message shows an ECR repository was created before the failure:
```
ECR Repository: 123456789012.dkr.ecr.us-east-1.amazonaws.com/bedrock-agentcore-soccer_analytics_agent
```

You may want to clean this up if you're not proceeding with deployment:
```bash
aws ecr delete-repository \
  --repository-name bedrock-agentcore-soccer_analytics_agent \
  --region us-east-1 \
  --force
```

---

## References

- [Starter Toolkit Source](https://github.com/aws/bedrock-agentcore-starter-toolkit/blob/main/src/bedrock_agentcore_starter_toolkit/notebook/runtime/bedrock_agentcore.py)
- [E2E Tutorial](https://github.com/awslabs/amazon-bedrock-agentcore-samples/blob/main/01-tutorials/07-AgentCore-E2E/lab-04-agentcore-runtime.ipynb)
- [AgentCore Documentation](https://docs.aws.amazon.com/bedrock-agentcore/)
