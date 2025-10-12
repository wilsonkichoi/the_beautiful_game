# Implementation Plan

## Overview

This implementation plan converts the soccer analytics AI agent design into a series of discrete, manageable coding tasks. Each task builds incrementally on previous work, following test-driven development principles and ensuring early validation of core functionality.

The plan prioritizes the AI agent backend first, followed by data processing, web interface, and finally cost control systems. All tasks focus on code implementation that can be executed by a coding agent within the development environment.

## Task List

- [x] 1. Set up project structure and core configuration
  - Create directory structure for CDK, Lambda functions, and Streamlit app
  - Implement centralized config.py with all configurable options and environment variable support
  - Set up pyproject.toml with uv dependency management for Python 3.12+
  - Create local_config.py for development environment overrides
  - _Requirements: 1.1, 3.5, 5.5, 5.11_

- [x] 2. Implement core data models and validation
  - [x] 2.1 Create DynamoDB data models for storing complete games JSON
    - Write simple GameDataRecord model storing games list as JSON with PDT timestamps
    - Implement DataManager with store/get operations using efficient DynamoDB Query (not scan)
    - Create simple validation for games data (no game ID required for POC)
    - Add manual testing: `uv run pytest tests/test_models.py -v`
    - _Requirements: 2.5, 2.6, 2.8_

  - [x] 2.2 Implement LLM-optimized data processing utilities
    - Write functions to store and retrieve complete games JSON from DynamoDB
    - Create simple data validation functions for extracted PDF data structure
    - Use timestamp-based versioning (created_on) for games data updates
    - Add manual testing: `uv run python tests/test_data_utils.py` (requires AWS SSO authentication: `aws sso login --profile <your-profile>` and DynamoDB table creation - see test file for detailed instructions)
    - _Requirements: 2.1, 2.2_

  - [x] 2.3 Write unit tests for data models and validation
    - Create test cases for Pydantic model validation with valid and invalid data
    - _Requirements: 2.5, 2.6, 2.8_

- [x] 3. Build PDF processing system with Bedrock Claude Sonnet 4.5
  - [x] 3.1 Implement PDFProcessor class with Bedrock Claude native PDF reading
    - Create PDFProcessor class using Bedrock Claude Sonnet 4.5's native PDF reading capabilities
    - Implement extract_game_info(pdf_file_buffer) method for local testing
    - Add upload_pdf(file_path) method for command-line testing
    - Include error handling for invalid PDFs and extraction failures
    - Add manual testing: `uv run python test_pdf_processor.py data/samples/sample-schedule.pdf` (requires AWS SSO authentication: `aws sso login --profile <your-profile>` for Bedrock access)
    - _Requirements: 1.2, 2.5, 3.7, 3.8_

  - [x] 3.2 Create Lambda function for S3-triggered PDF processing
    - Write Lambda handler that processes S3 upload events
    - Integrate PDFProcessor class with S3 download and DynamoDB storage
    - Implement retry logic with exponential backoff for processing failures
    - Add CloudWatch logging for processing status and errors
    - Add manual testing: `uv run python test_lambda_handler.py` (requires AWS SSO authentication: `aws sso login --profile <your-profile>`, S3 bucket creation: `aws s3 mb s3://test-soccer-pdfs --profile <your-profile>` and DynamoDB table from task 2.2)
    - _Requirements: 1.3, 2.9_

  - [x] 3.3 Write unit tests for PDF processing
    - Create test cases for PDF extraction with sample schedule PDF
    - Mock Bedrock API calls and test error handling scenarios
    - Verify extracted data matches expected Python dictionary structure
    - _Requirements: 2.5, 2.10_

- [x] 4. Implement Strands-based soccer analytics agent
  - [x] 4.1 Create SoccerAnalyticsAgent class with Bedrock Claude Sonnet 4.5
    - Implement SoccerAnalyticsAgent using Strands framework
    - Use Bedrock Claude Sonnet 4.5 as the LLM
    - Include the exact system prompt with 5-step analysis process
    - Implement analyze_query method with structured response parsing
    - Add manual testing: `uv run python test_agent.py "predict next Culture FC vs LBFC game"` (requires AWS SSO authentication: `aws sso login --profile <your-profile>` for Bedrock Claude Sonnet 4.5 access)
    - _Requirements: 1.1, 1.4, 2.1, 2.2_

  - [x] 4.2 Build AgentCore Runtime container and deployment logic
    - Research AWS AgentCore Runtime samples from https://github.com/awslabs/amazon-bedrock-agentcore-samples
    - Create Dockerfile in agentcore/ directory with Python 3.12 and Strands dependencies
    - Implement agentcore/app.py with BedrockAgentCoreApp integration
    - Add request/response handling for JSON payloads with SoccerAnalyticsAgent
    - Include authentication  validation for temporary AWS credentials
    - Create agentcore/requirements.txt with strands-ai and boto3 dependencies
    - Add manual testing: `docker build -t soccer-agent . && docker run -p 8080:8080 soccer-agent` (requires Docker installation and AWS SSO authentication: `aws sso login --profile <your-profile>` for local AgentCore testing)
    - _Requirements: 1.5, 1.6_

  - [x] 4.3 Write unit tests for agent functionality
    - Create test cases for agent query processing with sample game data
    - Mock LLM responses and verify structured output format
    - Test LLM provider fallback logic with simulated failures
    - _Requirements: 1.4, 2.1, 2.2_

- [x] 5. Create manual testing interface
  - [x] 5.1 Implement command-line testing interface (after PDF processor and agent are built)
    - Create scripts/manual_test.py with real PDF processing and agent testing
    - Implement command-line interface that uses actual PDFProcessor and SoccerAnalyticsAgent classes
    - Add JSON output saving for extracted game data inspection
    - Include error handling and user-friendly error messages
    - _Requirements: 3.7, 3.8, 3.9, 3.10_

- [ ] 6. Implement AWS CDK infrastructure with pure IaC approach
  - [x] 6.1 Create core AWS resources with CDK
    - Update DynamoDB table schema in soccer_analytics_stack.py to use PK="PK" and SK="created_on" (not "version")
    - Update S3 bucket configuration to add event notifications for Lambda trigger
    - Add IAM permissions for Lambda to invoke Bedrock and access DynamoDB
    - Configure S3 event trigger to Lambda for automatic PDF processing on .pdf uploads
    - Add Lambda layer or inline dependencies for boto3 and custom modules
    - _Requirements: 5.5, 5.6, 5.8_

  - [x] 6.2 Deploy AgentCore Runtime using bedrock-agentcore-starter-toolkit
    - Use existing agentcore/ directory with bedrock-agentcore-starter-toolkit
    - Deploy agent using `uv run python agentcore/deploy_agent.py`
    - Verify agent deployment and test endpoints
    - Document AgentCore Runtime ARN and endpoints
    - _Requirements: 1.5, 1.6, 5.5, 5.6_

  - [x] 6.3 Deploy Lambda functions via CDK
    - Update Lambda function deployment to use lambda_functions/pdf_processor_handler.py
    - Configure S3 event trigger for automatic PDF processing
    - Add CloudWatch log groups and monitoring
    - _Requirements: 5.6, 5.7_

- [ ] 7. Build comprehensive cost control and monitoring system
  - [x] 7.1 Implement AWS Budgets and CloudWatch alarms
    - Create AWS Budget with configurable spending limits ($50 default)
    - Set up CloudWatch alarms for 50%, 80%, and 100% budget thresholds
    - Implement SNS topics for cost alert notifications
    - Add cost tracking tags to all AWS resources
    - _Requirements: 8.1, 8.2, 8.3, 8.12_

  - [x] 7.2 Create kill switch Lambda function
    - Implement emergency shutdown Lambda that stops AgentCore Runtime and Lambda functions
    - Add selective service shutdown capabilities (preserve data services)
    - Create SNS integration for automatic kill switch triggers
    - Include audit logging for all cost control actions
    - _Requirements: 8.4, 8.5, 8.6, 8.7_

  - [x] 7.3 Add emergency stop CDK context integration
    - Implement CDK context variable support for emergency-stop flag
    - Create conditional resource deployment based on emergency stop state
    - Add recovery mode functionality for restarting services
    - Include cost estimation and warnings in CDK deployment
    - _Requirements: 8.8, 8.14_

- [ ] 8. Implement rate limiting and user management
  - [x] 8.1 Create global rate limiting system
    - Implement rate limiting using DynamoDB with TTL for automatic cleanup
    - Add global limit of 10 queries per minute across all users
    - Create rate limit checking and enforcement logic
    - Include user-friendly error messages when limits are exceeded
    - _Requirements: 8.9, 8.10_

  - [x] 8.2 Build AWS Cognito authentication system
    - Create Cognito User Pool for username/password authentication
    - Set up Cognito Identity Pool for temporary AWS credential generation
    - Implement IAM roles for authenticated users with AgentCore access
    - Add token validation and refresh logic
    - Add manual testing: `uv run python test_cognito_auth.py` (requires AWS SSO authentication: `aws sso login --profile <your-profile>`, then Cognito User Pool and Identity Pool creation: `aws cognito-idp create-user-pool --pool-name test-soccer-pool --profile <your-profile>` and `aws cognito-identity create-identity-pool --identity-pool-name test-soccer-identity --profile <your-profile>`)
    - _Requirements: 4.7, 4.8, 4.9, 4.10_

  - [x] 8.3 Write tests for rate limiting and authentication
    - Create test cases for rate limiting with concurrent requests
    - Test Cognito authentication flow and credential generation
    - Verify rate limit enforcement and reset behavior
    - _Requirements: 8.9, 8.10_

- [ ] 9. Build Streamlit web chat interface
  - [x] 9.1 Create core Streamlit chat application
    - Create app.py in project root with StreamlitChatApp class
    - Implement mobile-responsive design with custom CSS
    - Add Cognito authentication integration with login form
    - Create chat interface with message history and session state management
    - Include loading indicators and error handling for user interactions
    - Add manual testing: `uv run streamlit run app.py` (requires COGNITO_USER_POOL_ID, COGNITO_IDENTITY_POOL_ID, AGENT_RUNTIME_ARN environment variables)
    - _Requirements: 4.1, 4.2, 4.3, 4.5_

  - [x] 9.2 Integrate AgentCore Runtime with Streamlit
    - Implement AWS credentials management in Streamlit session state
    - Add AgentCore Runtime invocation using temporary credentials from Cognito
    - Create structured response display for soccer analytics predictions
    - Include rate limiting status display and user feedback
    - _Requirements: 4.10, 4.13, 4.14_

  - [x] 9.3 Implement secure Amplify deployment automation
    - Create deployment script (streamlit_app/deploy_amplify.py) that provisions Amplify app and configures environment variables from CDK outputs
    - Implement cleanup script (streamlit_app/destroy_amplify.py) for complete resource removal
    - Configure Amplify to load environment variables (AGENT_RUNTIME_ARN, COGNITO_USER_POOL_ID, COGNITO_IDENTITY_POOL_ID) from deployment
    - Add security validation to ensure no hardcoded AWS credentials or secrets in frontend code
    - Implement environment-based configuration (dev/test/prod) using Amplify environment variables
    - Create comprehensive deployment documentation (streamlit_app/DEPLOYMENT.md) with setup, testing, and cleanup instructions
    - Include security checklist: no access keys, no secrets, only public resource identifiers
    - Add manual testing: Deploy to Amplify, verify authentication works, test agent queries, cleanup resources
    - _Requirements: 4.1, 4.7, 5.6, 5.9_

- [ ] 10. Deployment operations and management refinement
  - [x] 10.1 Simplify infrastructure and resource naming
    - Remove monitoring stack from CDK (monitoring_stack.py and all references in app.py)
    - Change resource naming from `*-{env}-{dev}` to `soccer-analytics-{account_suffix}` where account_suffix is last 8 digits of AWS account ID
    - Update all stack names, resource names, and references in CDK code
    - Remove emergency-stop CDK context logic from app.py and soccer_analytics_stack.py
    - Delete obsolete files: wait_and_redeploy.py, kill switch scripts, emergency stop docs
    - Fix Lambda code duplication: update CDK bundling to copy src/ directory, delete duplicates from lambda_functions/
    - Delete production Dockerfiles (keep simple versions for POC): Dockerfile.optimized, Dockerfile.multistage
    - Ensure all IAM policies are complete and defined in CDK (no manual AWS CLI configuration needed)
    - Test deployment: `cdk deploy --profile <your-profile>`
    - _Requirements: 5.6, 5.7, 5.9_
    - _Reference: cleanup-action-plan.md (Phases 1-2)_

  - [x] 10.2 Enhance deployment visibility and validation
    - Update CDK deployment to show summary of created resources at the end
    - Add resource validation after deployment (verify Cognito, DynamoDB, S3 are accessible)
    - Create `scripts/show_resources.py` to display current state of all deployed resources
    - Standardize output format across all deployment scripts (CDK, AgentCore, Streamlit)
    - Include clear error messages when deployment fails with specific resource information
    - _Requirements: 5.6, 5.7_

  - [x] 10.3 Implement pause and resume operations
    - Create `scripts/pause_resources.py` with flags: --all, --ecs, --lambda, --cognito
    - Pause operations: stop ECS tasks, set Lambda concurrency to 0, disable Cognito users
    - Create `scripts/resume_resources.py` to reverse all pause actions
    - Ensure data preservation (S3, DynamoDB, Cognito data remains intact)
    - Display cost impact estimates when pausing/resuming resources
    - Add validation to confirm resources are actually paused/resumed
    - _Requirements: 8.1, 8.4, 8.5_

  - [x] 10.4 Improve cleanup scripts with proper scoping
    - ✅ Created `scripts/cleanup_all.sh` - comprehensive automated cleanup
    - ✅ Proper cleanup order: ECS → AgentCore → CDK
    - ✅ Scoped cleanup: AgentCore only removes AgentCore resources
    - ✅ Confirmation prompts showing resources to be deleted
    - ✅ Verification after cleanup confirms resources removed
    - ✅ Error reporting for failed deletions
    - ✅ Handles all resources including CDK helper Lambdas
    - ✅ Manual cleanup documentation in DEPLOYMENT_COMMANDS.md
    - _Requirements: 5.9, 8.6_
    - _Note: Completed as part of Task 10.1 - tested and verified_

  - [x] 10.5 Update documentation and conventions
    - Consolidate AgentCore documentation: 12 files → 4 files (README, DEPLOYMENT, SECURITY, FAQ)
    - Consolidate Streamlit documentation: 6 files → 3 files (README, TESTING_GUIDE, TROUBLESHOOTING)
    - Create deployment guide explaining simplified naming convention
    - Document pause/resume strategies for cost management
    - Add troubleshooting guide for common deployment issues
    - Document which cleanup script to use for each component
    - Include step-by-step instructions for first-time deployment
    - Document IAM policy structure and permissions
    - Update all references to deleted documentation files
    - _Requirements: 5.1, 5.4_
    - _Reference: cleanup-action-plan.md (Phases 3-5)_

## Implementation Notes

### Development Approach
- **Incremental Development**: Each task builds on previous work with clear dependencies
- **Early Testing**: Core functionality validated early through manual testing interface
- **Configuration-Driven**: All settings managed through config.py with environment overrides
- **Pure CDK**: No external deployment tools, everything defined in AWS CDK

### Testing Strategy
- **Unit Tests**: Comprehensive testing for all core functionality components
- **Manual Testing**: Each task includes CLI testing with AWS SSO authentication and AWS resource setup instructions
- **Integration Testing**: End-to-end validation of complete workflows
- **Load Testing**: Performance validation under realistic usage scenarios
- **AWS SSO Authentication**: All manual tests require AWS SSO login: `aws sso login --profile <your-profile>` before running
- **AWS Resources**: Tasks include specific AWS CLI commands for creating test resources when mocking is not feasible
- **Security**: Never use long-lived access keys - always authenticate via AWS SSO

### Key Dependencies
- **Tasks 1-2**: Foundation for all other work (configuration and data models)
- **Tasks 3-4**: Core functionality (PDF processing and AI agent)
- **Task 5**: Essential for development and debugging
- **Tasks 6-7**: Infrastructure and cost control
- **Tasks 8-9**: User interface and authentication
- **Task 10**: Deployment operations and management

### Success Criteria
- Single command deployment: `cdk deploy`
- Single command cleanup: `cdk destroy`
- Local testing: `uv run python test_interface.py extract data/samples/sample-schedule.pdf`
- Cost protection: Automatic shutdown at budget limits
- User experience: Mobile-friendly chat interface with authentication