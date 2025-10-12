# Testing Scripts

This directory contains manual testing scripts for the Soccer Analytics AI Agent. These scripts provide command-line interfaces for testing PDF processing, agent queries, and system integration with real AWS services.

## Prerequisites

Before running any test scripts, ensure you have:

1. **AWS SSO Authentication**
   ```bash
   aws sso login --profile <your-profile>
   ```

2. **DynamoDB Table Created**
   - Table name: `GameData` (production) or `GameData-Test` (testing)
   - See `tests/test_data_utils.py` for table creation instructions

3. **Bedrock Access Enabled**
   - Your AWS account must have access to Bedrock Claude Sonnet 4.5
   - Model ID: `us.anthropic.claude-sonnet-4-5-20250929-v1:0`

4. **Dependencies Installed**
   ```bash
   uv sync
   ```

## Main Testing Interface

### `manual_test.py` - Comprehensive Testing Interface

The primary testing interface that provides all core testing functionality.

**Commands:**

```bash
# Extract games from PDF
uv run python scripts/manual_test.py extract data/samples/sample-schedule.pdf

# Query the agent
uv run python scripts/manual_test.py query "predict next LBFC game"

# Show current game data
uv run python scripts/manual_test.py show-data

# Run complete test workflow (extract + query)
uv run python scripts/manual_test.py test-all data/samples/sample-schedule.pdf

# Use test table instead of production
uv run python scripts/manual_test.py extract data/samples/sample-schedule.pdf --test-table
```

**Features:**
- ✅ PDF extraction with Bedrock Claude Sonnet 4.5
- ✅ Agent query testing with Strands framework
- ✅ JSON output saving for inspection
- ✅ Colored terminal output for readability
- ✅ Comprehensive error handling
- ✅ User-friendly error messages
- ✅ Complete workflow testing

**Output:**
- `test_output/extracted_games.json` - Extracted game data
- `test_output/agent_response.json` - Agent query results
- `test_output/current_games.json` - Current DynamoDB data

## Specialized Testing Scripts

### `test_pdf_processor.py` - PDF Processing Only

Focused script for testing PDF extraction and storage.

```bash
uv run python scripts/test_pdf_processor.py data/samples/sample-schedule.pdf
```

**Use when:**
- Testing PDF extraction in isolation
- Debugging Bedrock API issues
- Validating game data structure

### S3 Upload - Upload Schedules for Processing

Upload PDF schedules to S3 to trigger Lambda processing.

```bash
# Get bucket name from CDK outputs
BUCKET_NAME=$(cat cdk-outputs.json | grep -o '"PdfBucketName": "[^"]*"' | cut -d'"' -f4)

# Upload with timestamp
aws s3 cp data/samples/sample-schedule.pdf s3://$BUCKET_NAME/sample-schedule-$(date +%s).pdf

# Upload with custom name
aws s3 cp schedule.pdf s3://$BUCKET_NAME/2024-fall-schedule.pdf

# Upload with specific profile
aws s3 cp schedule.pdf s3://$BUCKET_NAME/schedule.pdf --profile my-aws-profile
```

**Use when:**
- Testing S3-triggered Lambda processing
- Uploading new schedule PDFs
- Testing production workflow

## Deployment Visibility Scripts (Task 10.2)

### `show_resources.py` - View All Deployed Resources

**Best Practice:** Always know what resources are running to manage costs.

```bash
uv run python scripts/show_resources.py
```

**Shows:**
- CDK resources (S3, DynamoDB, Lambda, Cognito)
- AgentCore Runtime status (ECS cluster, service, tasks)
- Cost management reminders

**Use when:**
- Checking what's currently deployed
- Verifying resources before testing
- Managing costs and resource usage

### `validate_deployment.py` - Validate Deployment Health

**Best Practice:** Always validate after deployment to catch issues early.

```bash
uv run python scripts/validate_deployment.py
```

**Checks:**
- S3 bucket accessibility
- DynamoDB table status (ACTIVE)
- Lambda function existence
- Cognito User Pool configuration

**Use when:**
- After `cdk deploy` to verify success
- Before running tests to ensure infrastructure is ready
- When troubleshooting deployment issues

## Cost Management Scripts (Task 10.3)

### `pause_resources.py` - Pause Compute Resources

**Best Practice:** Pause compute resources when not in use to save costs while preserving all data.

```bash
# Pause all resources (ECS, Lambda, Cognito)
uv run python scripts/pause_resources.py --all

# Pause specific resources
uv run python scripts/pause_resources.py --ecs
uv run python scripts/pause_resources.py --lambda
uv run python scripts/pause_resources.py --cognito
```

**What gets paused:**
- ✅ ECS services (AgentCore Runtime) - stops all tasks
- ✅ Lambda functions - sets concurrency to 0 (prevents invocations)
- ✅ Cognito users - disables all users (prevents logins)

**What stays intact:**
- ✅ S3 buckets and data
- ✅ DynamoDB tables and data
- ✅ Cognito user data (just disabled, not deleted)
- ✅ All IAM roles and policies

**Cost savings:**
- ECS: ~$36/month per task (24/7 running)
- Lambda: Minimal (pay per invocation)
- Cognito: Minimal (pay per active user)

**Use when:**
- Not actively developing or testing
- Overnight or weekend breaks
- Between demo sessions
- Waiting for code reviews

### `resume_resources.py` - Resume Paused Resources

Resume compute resources that were paused by `pause_resources.py`.

```bash
# Resume all resources
uv run python scripts/resume_resources.py --all

# Resume specific resources
uv run python scripts/resume_resources.py --ecs
uv run python scripts/resume_resources.py --lambda
uv run python scripts/resume_resources.py --cognito

# Resume with custom ECS task count
uv run python scripts/resume_resources.py --all --ecs-count 2
```

**What gets resumed:**
- ✅ ECS services - starts tasks (default: 1 task)
- ✅ Lambda functions - removes concurrency limit
- ✅ Cognito users - re-enables all users

**Verification:**
- Script automatically verifies resources are resumed
- ECS tasks may take 1-2 minutes to fully start
- Lambda functions are immediately available

**ECS Endpoint Display:**
- 🌐 Automatically displays new public IP addresses for ECS services
- Shows Streamlit app URL (e.g., `http://<ECS_PUBLIC_IP>:8080`)
- Note: ECS tasks get new IPs each time they restart

**Use when:**
- Ready to resume development or testing
- Before running tests or demos
- After reviewing paused resources

## Utility Scripts

### `check_data_version.py` - Data Version Checker

Check the current data version and timestamp in DynamoDB.

```bash
uv run python scripts/check_data_version.py
```

### `validate_env.py` - Environment Validation

Validate AWS credentials and environment setup.

```bash
uv run python scripts/validate_env.py
```

### `resource_tracker.py` - Resource Discovery

Find AWS resources created by CDK deployment.

```bash
# Find all resources
uv run python scripts/resource_tracker.py

# Find resources by owner
uv run python scripts/resource_tracker.py --owner <developer-name>
```

## Testing Workflow

### 1. Initial Setup Test

```bash
# Validate environment
uv run python scripts/validate_env.py

# Check AWS authentication
aws sts get-caller-identity --profile <your-profile>
```

### 2. PDF Processing Test

```bash
# Extract and store games
uv run python scripts/manual_test.py extract data/samples/sample-schedule.pdf

# Verify data was stored
uv run python scripts/manual_test.py show-data
```

### 3. Agent Query Test

```bash
# Test agent with sample query
uv run python scripts/manual_test.py query "predict next LBFC game"

# Test with different queries
uv run python scripts/manual_test.py query "How has FC Premier performed this season?"
```

### 4. Complete Workflow Test

```bash
# Run full test (extract + query)
uv run python scripts/manual_test.py test-all data/samples/sample-schedule.pdf
```

### 5. S3 Upload Test (Optional)

```bash
# Get bucket name and upload to S3 to trigger Lambda
BUCKET_NAME=$(cat cdk-outputs.json | grep -o '"PdfBucketName": "[^"]*"' | cut -d'"' -f4)
aws s3 cp data/samples/sample-schedule.pdf s3://$BUCKET_NAME/sample-schedule-$(date +%s).pdf
```

## Troubleshooting

### "Unable to locate credentials"

**Solution:** Login to AWS SSO
```bash
aws sso login --profile <your-profile>
```

### "Token has expired"

**Solution:** Re-login to refresh session
```bash
aws sso login --profile <your-profile>
```

### "Table does not exist"

**Solution:** Create DynamoDB table
```bash
# See tests/test_data_utils.py for table creation
uv run python -c "from tests.test_data_utils import create_test_table; create_test_table()"
```

### "Bedrock access denied"

**Solution:** Verify Bedrock permissions
```bash
aws bedrock list-foundation-models --region us-east-1 --profile <your-profile>
```

### "Strands not installed"

**Solution:** Install dependencies
```bash
uv sync
# or
pip install strands-agents
```

## Output Files

All test scripts save output to the `test_output/` directory:

- `extracted_games.json` - Games extracted from PDF
- `agent_response.json` - Agent query responses
- `current_games.json` - Current DynamoDB data snapshot

These files are useful for:
- Inspecting extracted data structure
- Debugging agent responses
- Comparing data versions
- Manual verification

## Best Practices

1. **Always use AWS SSO** - Never use long-lived access keys
2. **Use test table for development** - Add `--test-table` flag
3. **Check output files** - Verify JSON structure after extraction
4. **Test incrementally** - Test each component before full workflow
5. **Monitor CloudWatch** - Check logs for detailed error information

## Requirements Mapping

This testing interface addresses the following requirements:

- **3.7**: `extract_game_info(pdf_file_buffer)` for local testing
- **3.8**: `upload_pdf(file_path)` for command-line testing  
- **3.9**: JSON output saving for extracted game data inspection
- **3.10**: Error handling and user-friendly error messages

## Related Documentation

- [Main README](../README.md) - Project overview and setup
- [Test Coverage](../tests/README.md) - Automated test documentation
- [AgentCore Testing](../agentcore/README.md) - AgentCore-specific testing
- [Requirements](../.kiro/specs/soccer-analytics-ai-agent/requirements.md) - Full requirements
- [Design](../.kiro/specs/soccer-analytics-ai-agent/design.md) - System design

## Support

For issues or questions:
1. Check CloudWatch Logs for detailed error information
2. Verify AWS SSO authentication is active
3. Ensure all prerequisites are met
4. Review the troubleshooting section above
5. Check the main project README for additional guidance
