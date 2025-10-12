# Requirements Document

## Introduction

This project aims to build an AI agent for the AWS AI Agent Global Hackathon that provides pre and post soccer game analytics via web chat. The system will analyze game schedules and results for a local soccer league (11 teams, 10 games per team maximum) for boys born in 2014. The agent will run on AWS AgentCore Runtime and provide insights through a mobile-friendly web chat interface.

The project follows a two-phase approach: Phase 1 focuses on the AI agent backend running on AWS AgentCore Runtime, and Phase 2 implements the web chat UI. The system must be deployable by anyone using their own AWS account through configurable credentials and environment variables.

## Requirements

### Requirement 1: AI Agent Backend Infrastructure

**User Story:** As a developer, I want to deploy an AI agent backend on AWS AgentCore Runtime, so that I can provide soccer analytics through a scalable, cloud-native platform.

#### Acceptance Criteria

1. WHEN the system is deployed THEN the AI agent SHALL run on AWS AgentCore Runtime using Bedrock Claude Sonnet 4.5 as the LLM
2. WHEN PDF game schedules are uploaded THEN the system SHALL use Bedrock Claude Sonnet 4.5's native PDF reading to parse and extract data into the specified Python structure, then store in DynamoDB
3. WHEN the PDF file is updated weekly with new results THEN the system SHALL process and integrate the new data automatically via Lambda triggers
4. WHEN the agent receives a query THEN it SHALL respond with relevant soccer analytics within 10 seconds using the specified 5-step analysis process
5. WHEN a user authenticates via Cognito THEN the backend SHALL accept temporary AWS credentials for AgentCore Runtime access
6. WHEN processing requests THEN the system SHALL validate authentication tokens and enforce proper access controls
7. IF the system encounters parsing errors THEN it SHALL log the error and provide a meaningful error message
8. WHEN deployed to a new AWS account THEN the system SHALL use configurable credentials without hardcoded values
9. WHEN setting up authentication THEN the system SHALL create Cognito User Pool and Identity Pool with appropriate IAM roles
10. WHEN testing locally THEN developers SHALL be able to use upload_pdf(file_path) and extract_game_info(pdf_file_buffer) functions
11. WHEN configuring the system THEN all settings SHALL be managed through config.py with environment variable overrides for credentials

#### Technical Specifications
- **Agent Framework**: Strands framework for agent implementation
- **LLM Model**: Bedrock Claude Sonnet 4.5 via Strands BedrockModel adapter
- **Agent Runtime**: AWS Bedrock AgentCore Runtime with Python 3.12+
- **Authentication**: AWS Cognito integration for secure access control
- **Authorization**: IAM roles and policies for AgentCore Runtime access via temporary credentials
- **Data Storage**: Amazon S3 for PDF files, DynamoDB for structured game data
- **PDF Processing**: Bedrock Claude Sonnet 4.5 native PDF reading capabilities (no image conversion required)
- **Processing Pipeline**: AWS Lambda functions for direct PDF processing and LLM-based data extraction
- **Configuration**: Centralized config.py with AWS Systems Manager Parameter Store for environment-specific settings
- **Local Testing**: Command-line interface for manual testing and development
- **Deployment Strategy**: AWS CDK for infrastructure + bedrock-agentcore-starter-toolkit for AgentCore Runtime deployment

#### Credential Management Strategy

**Local Development Environment**
- **AWS Credentials**: Use AWS SSO authentication (no long-lived access keys)
- **Bedrock Access**: AWS SSO provides automatic authentication for Bedrock Claude Sonnet 4.5
- **Configuration**: Local .env file with development-specific settings (excluded from git)
- **Mock Services**: Local testing uses mocked AWS services to avoid credential requirements for basic functionality testing
- **Credential Validation**: Startup checks to ensure required credentials are available before running

**Local Testing Environment**
- **Test Credentials**: Separate AWS account or IAM user with limited permissions for testing
- **Isolated Resources**: Test resources tagged and isolated from production
- **Environment Variables**: TEST_AWS_PROFILE or test-specific environment variables
- **Mock Fallbacks**: Ability to run tests with mocked services when AWS credentials unavailable
- **Credential Rotation**: Test credentials rotated regularly for security

**Resource Tracking and Cleanup Strategy**
- **Tagging Strategy**: All resources tagged with Environment (dev/test/prod), Owner (developer name), Project (soccer-analytics), and CreatedBy (CDK deployment ID)
- **Resource Inventory**: Automated scripts to list all resources by environment and owner
- **Cleanup Automation**: Scheduled cleanup of test resources older than 7 days
- **Cost Tracking**: Resource-level cost allocation tags for precise cost attribution
- **Deployment Isolation**: Each developer deployment uses unique stack names with developer identifier

**Production Deployment**
- **IAM Roles**: All AWS services use IAM roles with least privilege access
- **Cognito Integration**: End users authenticate via Cognito User Pool, receive temporary credentials via Identity Pool
- **Parameter Store**: Sensitive configuration stored in AWS Systems Manager Parameter Store with encryption
- **No Hardcoded Secrets**: Zero hardcoded API keys or credentials in code or CDK
- **Credential Rotation**: Automatic rotation of service credentials where possible

**CDK Deployment Credentials**
- **Deployment User**: Dedicated IAM user or role for CDK deployments with necessary permissions
- **Cross-Account**: Support for deploying to different AWS accounts via configurable credentials
- **Bootstrap**: CDK bootstrap process handles deployment credential setup
- **Environment Variables**: CDK_DEFAULT_ACCOUNT and CDK_DEFAULT_REGION for deployment targeting

#### LLM-Based PDF Parsing Approach
- **Native PDF Processing**: Use Bedrock Claude Sonnet 4.5's native PDF reading capabilities (no image conversion required)
- **Structured Output**: Prompt LLM to extract game data into the specified Python dictionary format
- **Error Handling**: LLM can handle variations in PDF layout, formatting, and text recognition issues
- **Flexibility**: Adapts to changes in PDF structure without requiring code updates
- **Validation**: LLM can validate extracted data and flag inconsistencies or missing information
- **Efficiency**: Direct PDF processing eliminates PDF-to-image conversion overhead

#### Agent Implementation Pattern
- **Framework**: Use Strands Agent class with system prompt and LLM configuration
- **System Prompt**: "You are an expert soccer analytics agent. Your sole purpose is to analyze a provided Python list of game data dictionaries to predict the outcome of a specified soccer match. [5-step analysis process with specific output format]"
- **Input Format**: JSON-formatted game data with current timestamp for context
- **Analysis Steps**: Team identification → scheduled game lookup → form analysis → strength of schedule → prediction
- **Output Format**: One-sentence match date + two-sentence team summaries + bulleted win/draw/loss probabilities
- **Data Scope**: Analysis limited to provided game data only, no external knowledge

#### Sample Agent Usage Pattern
```python
from strands import Agent
from strands.models import BedrockModel
import json
import datetime

# Configure Bedrock Model for Claude Sonnet 4.5
bedrock_model = BedrockModel(
    model_id="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    temperature=0.0,
    max_tokens=5000,
)

# System prompt defines agent behavior and output format
soccer_agent = Agent(
    model=bedrock_model,
    system_prompt=SOCCER_ANALYST_SYSTEM_PROMPT
)

# Formatted input with game data and user query
formatted_input = f"""
Current Time: {current_time}
Game Data: {json.dumps(games_data, indent=2)}
User Query: "{user_query}"
"""

# Execute analysis
prediction_result = soccer_agent.run(user_input=formatted_input)
```

### Requirement 2: Data Processing and Analytics

**User Story:** As a soccer coach or parent, I want to get pre-game and post-game analytics, so that I can understand team performance and upcoming match insights.

#### Data Processing Specifications

**PDF Upload and Storage**
- **Upload Method**: Direct S3 upload (no UI upload component) to maintain admin control over schedule updates
- **Access Control**: Only authorized users with S3 write permissions can upload schedule PDFs
- **Storage Location**: Uploaded PDFs stored in dedicated S3 bucket with versioning enabled
- **File Validation**: System SHALL validate PDF format, file size (<10MB), and content structure
- **Processing Trigger**: S3 upload event triggers Lambda function for automatic PDF processing
- **Backup Strategy**: Previous versions of PDFs maintained in S3 for rollback capability
- **Security**: Prevents unauthorized schedule modifications through UI access

**Terminal Upload Instructions**
- **AWS CLI Upload**: Get bucket name from CDK outputs and upload:
  ```bash
  BUCKET_NAME=$(cat cdk-outputs.json | grep -o '"PdfBucketName": "[^"]*"' | cut -d'"' -f4)
  aws s3 cp schedule.pdf s3://$BUCKET_NAME/schedule-$(date +%s).pdf
  ```
- **Upload Verification**: System SHALL confirm successful upload and processing via CloudWatch logs
- **Upload Permissions**: Requires S3 write permissions for the specific bucket

**Sample Input Data Format**
- **Single PDF File**: `sample-schedule.pdf` contains both game schedule and results in one document
- **Expected Teams**: 11 teams total (boys born in 2014)
- **Game Structure**: Maximum 10 games per team
- **Sample Data Location**: Sample PDF file SHALL be stored as `data/samples/sample-schedule.pdf`
- **Data References**: Use `#[[file:data/samples/sample-schedule.pdf]]` format to reference the sample file in spec documents
- **Weekly Updates**: The same PDF file gets updated weekly with new results, maintaining both historical and upcoming game data

**Data Storage Strategy**
- **Raw Data**: Complete extracted Python dictionary/JSON stored as single DynamoDB item for LLM processing
- **Simple Storage**: Single table item containing entire games list with timestamp for versioning
- **LLM-Optimized**: Whole dataset passed directly to LLM for analytics without complex queries
- **Query History**: User queries and agent responses stored for analytics and improvement
- **Data Versioning**: Each PDF upload creates new data version with timestamp
- **Data Retention**: Historical data retained for trend analysis and season comparisons

**Latest Data Usage**
- **Current Version**: Analytics agent SHALL always use the most recently uploaded and processed PDF data
- **Version Selection**: System SHALL automatically select the latest version based on upload timestamp
- **Data Freshness**: Agent responses SHALL indicate the data timestamp and last update time
- **Version Tracking**: DynamoDB partition key "LATEST" points to current active dataset
- **Historical Access**: Previous versions retained but not used for real-time analytics

**Expected Python Data Structure**
After PDF parsing, the system SHALL produce a list of game dictionaries with this exact structure:

```python
games_data = [
    {
        "date": "Saturday, September 06, 2025",
        "time": "10:50AM PDT",
        "home_team": "FC Premier (CA) B2014 HB - Black",
        "away_team": "Strikers FC Irvine 2014 Faye",
        "result": "4-4",  # Score for completed games
        "location": "Marina High School - Field SS1 9v9 Edinger"
    },
    {
        "date": "Sunday, October 05, 2025",
        "time": "12:25PM PDT", 
        "home_team": "Culture FC B14 Blue",
        "away_team": "Laguna Beach Football Club LBFC B14 Black",
        "result": "",  # Empty string for scheduled games
        "location": "La Quinta High School - JV"
    }
    # ... additional games
]
```

**Data Field Requirements:**
- `date`: Full date string format "Day, Month DD, YYYY"
- `time`: Time with PDT timezone (e.g., "10:50AM PDT")
- `home_team`: Full home team name including age group and division
- `away_team`: Full away team name including age group and division  
- `result`: Score string (e.g., "4-4") or empty string for unplayed games
- `location`: Venue name and field details

**Note**: Game ID is optional for POC simplicity

**Sample User Prompts**
- Pre-game prediction: "please make a prediction on the next culture fc vs lbfc game"
- Team analysis: "How has FC Premier performed this season?"
- Post-game analysis: "Analyze the recent Culture FC vs LBFC game result"
- General inquiry: "Show me upcoming matches for this weekend"
- Comparative: "Compare Culture FC and LBFC head-to-head record"

**Expected Output Format**
The agent SHALL provide structured responses with:
- One-sentence match date identification
- Two-sentence team summaries (form, stats, relevant opponent performance)
- Bulleted prediction with win/draw/loss percentages
- Analysis based solely on provided game data

#### Acceptance Criteria 

1. WHEN a pre-game query is made THEN the system SHALL provide team statistics, historical performance, and match predictions
2. WHEN a post-game query is made THEN the system SHALL provide game analysis, player performance insights, and comparative statistics
3. WHEN analyzing team data THEN the system SHALL consider win/loss records, goals scored/conceded, and head-to-head history
4. IF insufficient data exists for analysis THEN the system SHALL indicate data limitations and provide available insights
5. WHEN processing the PDF schedule THEN the system SHALL extract data into the exact Python dictionary structure specified above
6. WHEN parsing game data THEN each game SHALL include all required fields: date, time, home_team, away_team, result, and location
7. WHEN a PDF is uploaded directly to S3 THEN the system SHALL trigger automatic processing via S3 event notification
8. WHEN storing parsed data THEN the system SHALL store the complete games list as a single JSON document in DynamoDB
9. WHEN updating results THEN the system SHALL maintain data consistency and historical accuracy
10. WHEN testing the system THEN it SHALL successfully process the sample PDF file and produce the expected Python data structure
11. WHEN a new PDF is uploaded THEN the system SHALL create a new data version and update the "LATEST" pointer
12. WHEN analytics queries are made THEN the agent SHALL use only the most recent data version
13. WHEN uploading via terminal THEN users SHALL be able to use AWS CLI or provided upload scripts
14. WHEN data is processed THEN the system SHALL indicate the data timestamp in agent responses

### Requirement 3: Local Development and Testing

**User Story:** As a developer, I want to test the AI agent locally via terminal commands or Python scripts, so that I can develop and debug efficiently before deploying to AWS.

#### Testing Interface Specifications
- **PDF Upload Testing**: `upload_pdf(file_path)` function for local PDF processing
- **Data Extraction Testing**: `extract_game_info(pdf_file_buffer)` function for buffer-based processing
- **Command Line Interface**: `uv run python scripts/manual_test.py extract <pdf_path>` for terminal testing
- **Agent Query Testing**: `uv run python scripts/manual_test.py query '<query_text>'` for agent testing
- **S3 Upload Testing**: Use AWS CLI to upload to S3 and trigger Lambda processing
- **Configuration Testing**: Local config overrides for development environment

**Modular Agent Architecture**
- **Core Agent Module**: Standalone `SoccerAnalyticsAgent` class that can run independently of AWS AgentCore Runtime
- **Local Bedrock Testing**: Agent SHALL work with Bedrock Claude Sonnet 4.5 via AWS SSO authentication
- **Data Interface**: Agent accepts game data as Python dict/JSON, completely independent of DynamoDB or AWS services
- **Runtime Abstraction**: Clear separation between agent logic and AgentCore Runtime infrastructure for local testing
- **Mock Integration**: Local testing uses mock data and LLM responses when API keys unavailable
- **Standalone Execution**: Agent can be imported and used in any Python environment without AWS credentials
- **Direct API Access**: Local testing uses direct API calls to LLM providers, not AWS Bedrock

**Local Testing Credential Management**
- **Environment Setup**: Local .env file with development credentials (excluded from git)
- **AWS Profile**: Support for AWS CLI profiles via AWS_PROFILE environment variable
- **Mock Services**: Ability to run tests with mocked AWS services when credentials unavailable
- **Credential Management**: AWS SSO authentication for all AWS services including Bedrock
- **Test Isolation**: Separate test AWS account or IAM user with limited permissions
- **Authentication**: AWS SSO login required before running tests or local development

#### Acceptance Criteria

1. WHEN running local development THEN all Python commands SHALL use the `uv run` prefix
2. WHEN testing locally THEN the system SHALL provide terminal-based interaction with the agent
3. WHEN running tests THEN the system SHALL use `uv run pytest -q` for minimal output
4. IF local testing is performed THEN the system SHALL mock AWS services appropriately
5. WHEN setting up locally THEN the system SHALL use Python 3.12+ and uv for dependency management
6. WHEN running local scripts THEN the system SHALL validate agent responses and data processing accuracy
7. WHEN testing PDF processing THEN developers SHALL be able to call upload_pdf(file_path) from command line or Python scripts
8. WHEN testing data extraction THEN developers SHALL be able to call extract_game_info(pdf_file_buffer) with PDF bytes
9. WHEN using the test interface THEN the system SHALL save extracted data to JSON files for inspection
10. WHEN testing locally THEN the system SHALL provide command-line interface for testing PDF processing and agent queries
11. WHEN setting up local development THEN the system SHALL validate AWS credentials and LLM API keys on startup
12. WHEN AWS credentials are unavailable THEN the system SHALL fall back to mock services for basic functionality testing
13. WHEN using local testing THEN developers SHALL be able to use AWS CLI profiles or environment variables for credential management
14. WHEN running tests THEN the system SHALL use isolated test resources to avoid impacting production data
15. WHEN testing the agent locally THEN it SHALL run independently without AWS AgentCore Runtime dependencies
16. WHEN LLM API keys are available THEN local agent testing SHALL use real LLM calls for validation
17. WHEN developing the agent THEN it SHALL be modular with clear separation between agent logic and runtime infrastructure

### Requirement 4: Web Chat Interface

**User Story:** As a user, I want to interact with the soccer analytics agent through a mobile-friendly web chat, so that I can easily access insights on any device.

#### Web Interface Specifications

**UI Framework**
- **Framework**: Streamlit for rapid Python-based web development
- **Authentication**: AWS Cognito User Pool for username/password management
- **Token Management**: AWS Cognito Identity Pool for temporary AWS credentials
- **Chat Component**: Streamlit chat elements with session state management
- **Styling**: Custom CSS for mobile-responsive design
- **Deployment**: AWS Amplify Hosting with Cognito integration
- **Real-time Updates**: Streamlit's built-in reactivity for live chat experience
- **Session Management**: Streamlit session state for conversation context and auth tokens

**Authentication Flow**
1. **User Login**: Username/password authentication via AWS Cognito User Pool
2. **Token Exchange**: Cognito returns JWT tokens for authenticated users
3. **Temporary Credentials**: Cognito Identity Pool exchanges JWT for temporary AWS credentials
4. **AgentCore Access**: Temporary credentials used to invoke AgentCore Runtime
5. **Session Management**: Streamlit maintains auth state and handles token refresh

**Chat Interface Features**
- **Message History**: Persistent chat history within session
- **Typing Indicators**: Loading spinners during agent processing
- **Message Formatting**: Structured display of predictions and analytics
- **Mobile Optimization**: Responsive design for phone and tablet usage
- **Error Handling**: User-friendly error messages and retry options
- **Rate Limiting**: Display rate limit status and remaining queries to users
- **Data Management**: Interface to view current data status and last update timestamp

**User Management and Local Testing**
- **Initial Admin User**: CDK deployment creates initial admin user with username "admin" and auto-generated password
- **Admin Credentials**: Initial admin username/password stored in AWS Systems Manager Parameter Store and displayed in CDK output
- **User Creation Methods**: 
  - Admin can create users via AWS Cognito console (Users tab → Create user)
  - CLI command: `aws cognito-idp admin-create-user --user-pool-id <pool-id> --username <username> --temporary-password <temp-pass>`
  - Provided Python script: `uv run python scripts/create_user.py --username <name> --email <email>`
- **Password Management**: Users receive temporary passwords and must change on first login
- **Local UI Testing**: Streamlit app SHALL run locally with configurable backend (local agent or AWS AgentCore)
- **Backend Switching**: Local UI can connect to either local agent instance or deployed AWS AgentCore Runtime
- **Development Mode**: Local UI bypasses Cognito authentication for development testing

#### Acceptance Criteria

1. WHEN accessing the web interface THEN it SHALL be built with Streamlit and be mobile-friendly and responsive
2. WHEN sending a chat message THEN the system SHALL provide real-time responses using Streamlit's reactivity
3. WHEN using the chat interface THEN it SHALL maintain conversation context using Streamlit session state
4. IF the agent is processing a request THEN the interface SHALL show Streamlit loading indicators
5. WHEN displaying analytics THEN the interface SHALL present data in a clear, readable format with proper formatting
6. WHEN the chat session is active THEN it SHALL handle connection interruptions gracefully with error recovery
7. WHEN a user accesses the interface THEN they SHALL be required to authenticate with username/password via AWS Cognito
8. WHEN authentication succeeds THEN the system SHALL obtain temporary AWS credentials for AgentCore Runtime access
9. WHEN tokens expire THEN the system SHALL automatically refresh credentials or prompt for re-authentication
10. WHEN making AgentCore requests THEN the system SHALL use the temporary credentials obtained from Cognito Identity Pool
11. WHEN a PDF is uploaded to S3 THEN the system SHALL automatically process it and update data status
12. WHEN PDF processing completes THEN the system SHALL update the data timestamp visible to users
13. WHEN a user makes queries THEN the system SHALL enforce configurable rate limits per user/session
14. WHEN rate limits are reached THEN the system SHALL inform the user and display reset time
15. WHEN CDK deploys THEN it SHALL create initial admin user credentials and display them in deployment output
16. WHEN running UI locally THEN it SHALL support both local agent and AWS AgentCore Runtime backends via configuration
17. WHEN in development mode THEN local UI SHALL bypass authentication for easier testing with mock data
18. WHEN testing locally with AWS backend THEN UI SHALL use real Cognito authentication and temporary credentials
19. WHEN testing locally with local backend THEN UI SHALL connect directly to local agent instance without AWS
20. WHEN admin needs to create users THEN they SHALL use AWS Cognito console, CLI commands, or provided Python scripts

### Requirement 5: Deployment and Configuration Management

**User Story:** As a developer, I want to clone the repository and deploy it to my own AWS account, so that I can test and customize the system independently.

#### Infrastructure and Deployment Specifications

**Hybrid Infrastructure as Code Approach**
- **Core Infrastructure**: AWS CDK for DynamoDB, S3, Lambda, Cognito, and monitoring resources
- **AgentCore Runtime**: bedrock-agentcore-starter-toolkit for AgentCore Runtime deployment and management
- **No Manual Setup**: Minimal manual AWS console configuration required
- **Two-Step Deployment**: `cdk deploy` for infrastructure, then `uv run python agentcore/deploy_agent.py` for AgentCore Runtime
- **Easy Cleanup**: Single `cdk destroy` command to destroy entire stack
- **Resource Isolation**: Each deployment creates isolated resources with unique naming
- **AgentCore Integration**: Direct CDK constructs for AgentCore Runtime, ECR repositories, and execution roles
- **Reference Implementation**: Use AWS AgentCore official samples as reference patterns, but implement everything through pure CDK

**Deployment Credential Requirements**
- **CDK Bootstrap**: AWS account must be CDK bootstrapped with appropriate permissions
- **Deployment Role**: IAM user or role with permissions for all required AWS services (AgentCore, Lambda, S3, DynamoDB, Cognito, etc.)
- **Cross-Account Support**: Configurable deployment to different AWS accounts via environment variables
- **Credential Validation**: Pre-deployment checks to ensure sufficient permissions exist
- **Permission Documentation**: Clear documentation of minimum required IAM permissions for deployment

**Cost Control and Kill Switch Architecture**
- **Budget Monitoring**: AWS Budgets with configurable spending limits (default: $50/month)
- **Cost Alerts**: CloudWatch alarms at 50%, 80%, and 100% of budget threshold
- **Automatic Kill Switch**: Lambda function triggered by budget alerts to stop/delete expensive resources
- **Manual Kill Switch**: Simple script or CDK context variable to immediately stop all services
- **Resource Tagging**: All resources tagged for cost tracking and automated shutdown
- **Spending Dashboard**: CloudWatch dashboard showing real-time costs by service

**Kill Switch Implementation**
- **Emergency Stop**: `cdk deploy --context emergency-stop=true` to stop AgentCore Runtime and Lambda functions
- **Budget Breach**: Automatic shutdown when budget exceeds 100% threshold
- **Service Pause**: Ability to pause AgentCore Runtime without destroying data
- **Gradual Shutdown**: Stop expensive services first (AgentCore, Lambda), keep data services (S3, DynamoDB)
- **Recovery Mode**: Easy restart after cost review with `cdk deploy --context emergency-stop=false`

**Deployment Architecture**
- **Backend**: AWS AgentCore Runtime + Lambda functions (all via CDK)
- **Authentication**: AWS Cognito User Pool + Identity Pool for secure access
- **Frontend**: Streamlit app deployed to AWS Amplify Hosting with Cognito integration
- **Infrastructure**: Pure AWS CDK with Python for ALL resource provisioning
- **Cost Monitoring**: AWS Budgets, CloudWatch, and automated cost controls
- **Configuration**: Environment variables and AWS Parameter Store for settings

**Monitoring and Notification Infrastructure**
- **SNS Topic**: Created by CDK for system notifications (cleanup, alerts, errors)
- **Email Subscription**: CDK creates email subscription using ADMIN_EMAIL environment variable
- **CloudWatch Events**: CDK creates scheduled events for automated cleanup
- **Lambda Functions**: CDK deploys cleanup Lambda with proper IAM permissions
- **Notification Types**: Resource cleanup reports, cost alerts, system errors

**Documentation Requirements**
- **Setup Guide**: Step-by-step instructions from git clone to running system
- **Architecture Overview**: Clear explanation of how all components work together
- **Deployment Guide**: Detailed AWS deployment instructions with prerequisites
- **Local Development**: Complete local setup and testing instructions
- **Troubleshooting**: Common issues and solutions
- **Cleanup Guide**: Instructions to completely remove all AWS resources
- **Cost Estimation**: Expected AWS costs and how to monitor them

**Local Development Setup**
- **Backend Testing**: Local Strands agent testing with `uv run python test_agent.py`
- **Frontend Development**: Local Streamlit development with `uv run streamlit run app.py`
- **PDF Processing**: Local testing with sample PDF using `uv run python parse_pdf.py`
- **Integration Testing**: Local end-to-end testing with mock AWS services

**Development Environment Credential Setup**
- **AWS Authentication**: AWS SSO authentication (no long-lived access keys)
- **Bedrock Access**: Automatic via AWS SSO - no separate API keys needed
- **Local Configuration**: .env file for development settings (git-ignored)
- **AWS Profile Support**: Alternative to environment variables via AWS_PROFILE
- **Credential Validation**: Startup checks ensure all required credentials are available
- **Mock Fallbacks**: Local development can run with mocked services when AWS credentials unavailable

#### Acceptance Criteria

1. WHEN cloning the repository THEN comprehensive setup documentation SHALL be provided for both local development and AWS deployment
2. WHEN deploying to AWS THEN credentials SHALL be managed through environment variables or AWS services
3. WHEN configuring the system THEN no sensitive data SHALL be stored in code or git repository
4. IF deployment fails THEN clear error messages and troubleshooting steps SHALL be provided
5. WHEN setting up AWS resources THEN ALL resources INCLUDING AgentCore Runtime SHALL be defined in pure AWS CDK with no external tools
6. WHEN deploying the system THEN it SHALL be deployable with a single `cdk deploy` command from a clean AWS accountth a single `cdk deploy` command from a clean AWS account
7. WHEN cleaning up THEN all AWS resources SHALL be removable with a single `cdk destroy` command
8. WHEN multiple developers deploy THEN each SHALL have isolated AWS resources without conflicts
9. WHEN developing locally THEN developers SHALL be able to test both Streamlit UI and Strands agent independently
10. WHEN following documentation THEN any developer SHALL be able to clone, deploy, and run the system successfully
11. WHEN setting up local development THEN the system SHALL provide clear instructions for credential configuration
12. WHEN deploying to AWS THEN the system SHALL validate deployment credentials before attempting resource creation
13. WHEN using different AWS accounts THEN the system SHALL support configurable deployment targets via environment variables
14. WHEN credentials are missing or invalid THEN the system SHALL provide specific error messages and remediation steps
15. WHEN setting up for the first time THEN the system SHALL include credential setup validation scripts
16. WHEN deploying AgentCore Runtime THEN the system SHALL use bedrock-agentcore-starter-toolkit for simplified deployment and management
11. WHEN deploying THEN the system SHALL automatically create AWS Budget with configurable spending limits
12. WHEN costs approach budget thresholds THEN the system SHALL send alerts at 50%, 80%, and 100% of budget
13. WHEN budget is exceeded THEN the system SHALL automatically trigger kill switch to stop expensive services
14. WHEN emergency stop is needed THEN developers SHALL be able to immediately stop services with `cdk deploy --context emergency-stop=true`
15. WHEN services are stopped THEN data SHALL be preserved in S3 and DynamoDB for later recovery
16. WHEN restarting after emergency stop THEN the system SHALL resume normal operation with `cdk deploy --context emergency-stop=false`

### Requirement 6: Data Security and Privacy

**User Story:** As a system administrator, I want to ensure that all soccer data and user interactions are secure, so that privacy and data integrity are maintained.

#### Acceptance Criteria

1. WHEN handling PDF uploads THEN the system SHALL validate file types and scan for malicious content
2. WHEN storing data THEN it SHALL be encrypted at rest using AWS encryption services
3. WHEN transmitting data THEN it SHALL use HTTPS/TLS encryption
4. IF unauthorized access is attempted THEN the system SHALL log the attempt and deny access
5. WHEN processing user queries THEN personal information SHALL not be logged or stored unnecessarily
6. WHEN managing AWS resources THEN the system SHALL follow least privilege access principles

### Requirement 7: POC Performance Requirements

**User Story:** As a hackathon participant, I want the system to handle basic usage for demonstration purposes while keeping costs minimal, so that I can showcase the concept without exceeding budget constraints.

#### Acceptance Criteria

1. WHEN processing analytics queries THEN response time SHALL be under 10 seconds for standard requests
2. WHEN the system handles up to 1000 requests per day THEN it SHALL operate within the $50 monthly budget
3. WHEN multiple users access the system concurrently THEN it SHALL handle up to 5 concurrent requests without errors
4. IF the system experiences higher than expected load THEN rate limiting SHALL prevent cost overruns
5. WHEN storing game data THEN the system SHALL use cost-optimized storage (single DynamoDB table)
6. WHEN deploying updates THEN brief downtime is acceptable for this POC environment

### Requirement 8: Cost Control and Budget Management

**User Story:** As a system administrator, I want comprehensive cost controls and automatic kill switches, so that I can prevent runaway costs and maintain budget discipline.

#### Cost Control Specifications

**Budget Monitoring and Alerts**
- **Default Budget**: $50 total spending limit for POC (configurable via CDK context)
- **Multi-Tier Alerts**: CloudWatch alarms at 50%, 80%, and 100% of budget
- **Real-Time Tracking**: CloudWatch dashboard showing costs by service and time period
- **Cost Attribution**: Detailed tagging strategy for tracking costs by component
- **POC Optimization**: Budget sized for ~1000 total requests (~$5 expected cost)

**Automatic Kill Switch System**
- **Budget Breach Response**: Automatic shutdown when 100% budget threshold is exceeded
- **Service Priority**: Stop expensive services first (AgentCore Runtime, Lambda), preserve data services
- **Notification System**: SNS alerts to administrators when kill switch is triggered
- **Recovery Planning**: Automated cost analysis and recommendations before restart
- **Audit Trail**: Complete logging of all cost-related actions and decisions

**Manual Emergency Controls**
- **Immediate Stop**: `cdk deploy --context emergency-stop=true` stops all compute services instantly
- **Selective Shutdown**: Ability to stop individual services while keeping others running
- **Cost Estimation**: Pre-deployment cost estimates and warnings for expensive operations
- **Usage Limits**: Hard limits on AgentCore invocations and Lambda executions
- **Resource Scaling**: Automatic scaling down during low usage periods

**Rate Limiting Integration**
- **Global Limit**: 10 queries per minute globally across all users
- **Implementation**: Simple counter in DynamoDB with TTL for automatic reset
- **Configuration**: Rate limit configurable via AWS Systems Manager Parameter Store
- **User Feedback**: Clear messaging when limit is reached with reset time
- **Cost Protection**: Rate limiting as first line of defense against runaway costs

#### Acceptance Criteria

1. WHEN deploying the system THEN it SHALL automatically create AWS Budget with configurable spending limits
2. WHEN costs reach 50% of budget THEN the system SHALL send warning alerts to administrators
3. WHEN costs reach 80% of budget THEN the system SHALL send urgent alerts and recommend action
4. WHEN costs exceed 100% of budget THEN the system SHALL automatically trigger kill switch to stop expensive services
5. WHEN kill switch is triggered THEN AgentCore Runtime and Lambda functions SHALL be stopped immediately
6. WHEN services are stopped THEN S3 and DynamoDB data SHALL be preserved for recovery
7. WHEN emergency stop is executed THEN all compute services SHALL stop within 5 minutes
8. WHEN restarting after emergency stop THEN the system SHALL require explicit confirmation and cost review
9. WHEN any user makes agent queries THEN the system SHALL enforce a global limit of 10 queries per minute
10. WHEN the rate limit is exceeded THEN the system SHALL block requests with clear messaging about reset time
11. WHEN configuring limits THEN administrators SHALL be able to adjust budget and rate limits via CDK context or Parameter Store
12. WHEN monitoring usage THEN the system SHALL provide real-time cost tracking and usage analytics
13. WHEN costs are trending upward THEN the system SHALL provide early warning notifications
14. WHEN deploying THEN the system SHALL estimate and display expected monthly costs

### Requirement 9: Credential Management and Security

**User Story:** As a developer and system administrator, I want comprehensive credential management across all environments, so that I can securely develop, test, and deploy the system without exposing sensitive information.

#### Credential Management Specifications

**Development Environment Credentials**
- **AWS Access**: AWS SSO authentication for all AWS services
- **Bedrock Access**: Bedrock Claude Sonnet 4.5 access via AWS SSO (no separate API keys)
- **Local Configuration**: .env file for development settings (git-ignored)
- **Validation**: Startup credential validation with clear error messages
- **Mock Fallbacks**: Ability to run with mocked services when credentials unavailable

**Testing Environment Credentials**
- **Isolated AWS Account**: Separate AWS account or IAM user with limited permissions
- **Test-Specific Keys**: Separate LLM API keys for testing to avoid production quota usage
- **Credential Rotation**: Regular rotation of test credentials for security
- **Resource Tagging**: All test resources tagged for easy identification and cleanup

**Resource Lifecycle Management**
- **Creation Tracking**: All resources tagged with creation timestamp, owner, and purpose
- **Automated Inventory**: Daily AWS resource scans to maintain inventory of all deployed resources
- **Cleanup Policies**: Automated cleanup of test resources based on age and usage patterns
- **Cost Attribution**: Detailed cost tracking per developer, environment, and resource type
- **Orphan Detection**: Automated detection and cleanup of orphaned resources

**Production Environment Credentials**
- **IAM Roles**: All AWS services use IAM roles with least privilege access
- **Cognito Integration**: End-user authentication via Cognito User Pool and Identity Pool
- **Parameter Store**: Encrypted storage of sensitive configuration in AWS Systems Manager
- **Temporary Credentials**: All user access via temporary credentials from Cognito Identity Pool
- **No Hardcoded Secrets**: Zero hardcoded credentials in code, CDK, or configuration files

**Deployment Credentials**
- **CDK Bootstrap**: AWS account bootstrapped with CDK deployment permissions
- **Cross-Account Support**: Configurable deployment to different AWS accounts
- **Permission Validation**: Pre-deployment checks for required IAM permissions
- **Deployment Isolation**: Each deployment creates uniquely named resources

**Resource Tracking Implementation**
- **Stack Naming Convention**: `soccer-analytics-{environment}-{developer-id}-{timestamp}`
- **Developer ID Source**: Derived from DEVELOPER_NAME environment variable (sanitized to alphanumeric-dash format)
- **Resource Tags**: Mandatory tags on all resources: Environment, Owner, Project, CreatedAt, Purpose
- **Inventory Database**: DynamoDB table tracking all deployed resources with metadata
- **Cleanup Scripts**: Automated scripts for resource discovery, cost analysis, and cleanup
- **Resource Lifecycle**: Automatic tagging of resource creation, last access, and scheduled deletion

**Environment-Specific Resource Management**
- **Development**: Resources prefixed with `dev-{developer-name}`, auto-cleanup after 3 days of inactivity
- **Testing**: Resources prefixed with `test-{test-suite}`, auto-cleanup after 7 days
- **Production**: Resources prefixed with `prod`, manual cleanup only with approval
- **Monitoring Infrastructure**: SNS topics, cleanup Lambda, CloudWatch Events excluded from auto-cleanup
- **Shared Resources**: Common resources (like base networking) tagged as shared and excluded from auto-cleanup

**Monitoring Stack Cleanup Strategy**
- **Manual Only**: Monitoring stacks require explicit manual deletion via CDK destroy
- **Developer Responsibility**: Each developer must clean up their own monitoring stack when done
- **Cleanup Order**: Delete application stacks first, then monitoring stack last
- **Confirmation Required**: Multiple confirmation steps before monitoring stack deletion
- **Final Notification**: Last notification sent before SNS topic deletion

**Automated Cleanup Implementation**
- **CloudWatch Events**: Daily scheduled Lambda function to scan and cleanup old resources
- **Manual Cleanup**: Developers run cleanup scripts locally or via CI/CD
- **Cleanup Criteria**: Resources older than threshold AND tagged as test/dev environment AND not monitoring infrastructure
- **Protected Resources**: SNS topics, cleanup Lambda, CloudWatch Events, and monitoring stack never auto-deleted
- **Safety Checks**: Multiple confirmation steps and dry-run capabilities
- **Notification**: SNS topic and subscription created by CDK for cleanup alerts
- **Infrastructure**: All cleanup infrastructure (Lambda, CloudWatch Events, SNS) defined in CDK

**Credential Security Practices**
- **Git Exclusion**: All credential files excluded from version control
- **Encryption**: Sensitive data encrypted at rest and in transit
- **Least Privilege**: Minimum required permissions for each credential type
- **Audit Trail**: Logging of credential usage and access patterns
- **Rotation Strategy**: Regular rotation of long-lived credentials

#### Acceptance Criteria

1. WHEN setting up local development THEN the system SHALL provide clear credential configuration instructions
2. WHEN credentials are missing THEN the system SHALL provide specific error messages and remediation steps
3. WHEN using AWS services locally THEN developers SHALL be able to use AWS CLI profiles or environment variables
4. WHEN LLM API keys are unavailable THEN the system SHALL gracefully degrade or use mock responses
5. WHEN deploying to AWS THEN the system SHALL validate deployment credentials before resource creation
6. WHEN multiple developers deploy THEN each SHALL use isolated AWS resources without credential conflicts
7. WHEN testing THEN the system SHALL use separate test credentials to avoid impacting production quotas
8. WHEN storing sensitive configuration THEN it SHALL be encrypted and never committed to version control
9. WHEN users authenticate THEN they SHALL receive temporary credentials with appropriate permissions
10. WHEN credentials expire THEN the system SHALL handle renewal automatically or prompt for re-authentication
11. WHEN deploying AgentCore Runtime THEN the system SHALL use bedrock-agentcore-starter-toolkit for deployment automation
12. WHEN validating setup THEN the system SHALL include credential validation scripts for first-time setup
13. WHEN credentials are compromised THEN the system SHALL support rapid credential rotation
14. WHEN auditing access THEN the system SHALL log all credential usage for security monitoring
15. WHEN deploying resources THEN all resources SHALL be tagged with Environment, Owner, Project, CreatedAt, and Purpose
16. WHEN tracking resources THEN the system SHALL maintain an inventory of all deployed resources in DynamoDB
17. WHEN cleaning up test resources THEN the system SHALL automatically delete resources older than 7 days
18. WHEN multiple developers deploy THEN each SHALL use unique stack names to prevent resource conflicts
19. WHEN monitoring costs THEN the system SHALL provide cost breakdown by developer, environment, and resource type
20. WHEN detecting orphaned resources THEN the system SHALL alert administrators and provide cleanup recommendations
21. WHEN deploying infrastructure THEN CDK SHALL create SNS topic for notifications with email subscription using ADMIN_EMAIL
22. WHEN automated cleanup runs THEN it SHALL send notifications to the CDK-created SNS topic
23. WHEN system errors occur THEN they SHALL be published to the SNS topic for administrator notification
24. WHEN automated cleanup scans for old resources THEN it SHALL exclude monitoring infrastructure (SNS, Lambda, CloudWatch Events)
25. WHEN manual cleanup is performed THEN it SHALL protect monitoring stacks from deletion
26. WHEN monitoring stack cleanup is requested THEN it SHALL require explicit manual confirmation
27. WHEN monitoring stack is being deleted THEN it SHALL send final notification before SNS topic deletion
28. WHEN monitoring stack cleanup detects dependent application stacks THEN it SHALL warn and offer to delete them first

### Requirement 10: Monitoring and Observability

**User Story:** As a system administrator, I want to monitor the AI agent's performance and health, so that I can ensure reliable service and quickly identify issues.

#### Acceptance Criteria

1. WHEN the system is running THEN it SHALL provide health check endpoints
2. WHEN errors occur THEN they SHALL be logged with appropriate detail for debugging
3. WHEN monitoring system performance THEN metrics SHALL be available through AWS CloudWatch
4. IF system anomalies are detected THEN alerts SHALL be generated for administrators
5. WHEN analyzing usage patterns THEN the system SHALL provide insights into user interactions
6. WHEN troubleshooting issues THEN comprehensive logs SHALL be available for analysis
7. WHEN tracking costs THEN the system SHALL monitor AgentCore Runtime usage and associated costs