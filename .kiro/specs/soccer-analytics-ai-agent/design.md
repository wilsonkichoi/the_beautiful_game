# Design Document

## Overview

This document outlines the technical design for a soccer analytics AI agent built for the AWS AI Agent Global Hackathon. The system provides pre and post-game analytics through a web chat interface, leveraging AWS AgentCore Runtime with Strands framework for intelligent analysis of soccer game data.

The architecture follows a serverless, event-driven design with comprehensive cost controls and a pure Infrastructure as Code approach using AWS CDK. The system processes PDF schedules using LLM vision capabilities and provides real-time analytics through a mobile-friendly Streamlit web interface.

## Architecture

### High-Level Architecture

![Soccer Analytics AI Agent Architecture](../../../generated-diagrams/soccer-analytics-architecture.png)

**Architecture Overview:**
- **User Interface**: Streamlit web app hosted on AWS Amplify with mobile-responsive design
- **Authentication**: AWS Cognito for user management and temporary credential generation
- **AI Agent**: AgentCore Runtime with Strands framework using Claude Sonnet 4.5 as primary LLM
- **Data Processing**: S3-triggered Lambda functions using Claude Sonnet 4.5's native PDF reading capabilities
- **Storage**: DynamoDB for game data and Parameter Store for configuration management
- **Cost Control**: Comprehensive budget monitoring with automatic kill switches

### Component Interaction Flow

1. **User Authentication**: Streamlit app authenticates via Cognito User Pool
2. **Credential Exchange**: Identity Pool provides temporary AWS credentials
3. **Chat Interaction**: User queries sent to AgentCore Runtime
4. **Agent Processing**: Strands agent analyzes game data and generates insights
5. **Data Retrieval**: Agent queries DynamoDB for historical game data
6. **Response Delivery**: Structured analytics returned to web interface

### PDF Processing Pipeline

```mermaid
sequenceDiagram
    participant Admin as Admin
    participant S3 as S3 Bucket
    participant Lambda as PDF Processor
    participant Bedrock as LLM Vision
    participant DDB as DynamoDB
    
    Admin->>S3: Upload PDF schedule
    S3->>Lambda: Trigger processing event
    Lambda->>Bedrock: Send PDF pages as images
    Bedrock->>Lambda: Return structured game data
    Lambda->>DDB: Store parsed games
    Lambda->>DDB: Update data timestamp
```

## Configuration Management

### Configuration Structure (config.py)

```python
import os
from typing import Optional

class Config:
    """Centralized configuration management with environment variable fallbacks"""
    
    # LLM Configuration
    DEFAULT_LLM_PROVIDER: str = "claude"  # Bedrock Claude Sonnet 4.5 only
    
    # Model Specifications
    CLAUDE_MODEL: str = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
    
    # System Prompt
    SOCCER_ANALYST_SYSTEM_PROMPT: str = """You are an expert soccer analytics agent. Your sole purpose is to analyze a provided Python list of game data dictionaries to predict the outcome of a specified soccer match.

You will be given the current date and time to distinguish between completed games (which have a 'result') and upcoming games (which do not).

Your analysis MUST follow these steps:
1. Identify the two teams from the user's query.
2. Scan the provided data to find the next scheduled game between these two teams.
3. Analyze all past games for both teams to determine their form. This includes calculating their win/loss/draw record, goals scored, and goals conceded.
4. Perform a "strength of schedule" analysis by identifying any common opponents the two teams have played. Directly compare their performance against those common opponents.
5. Synthesize your findings into a concise, data-driven prediction. DO NOT use any external knowledge outside of the provided game data.

Your final output must strictly adhere to the following format:
- A one-sentence statement identifying the date of the upcoming match.
- A two-sentence summary for the first team, focusing on their recent form, offensive/defensive stats, and performance against relevant opponents.
- A two-sentence summary for the second team, focusing on their recent form, offensive/defensive stats, and performance against relevant opponents.
- A final "Prediction" section containing a bulleted list of win/draw probabilities in percentages."""
    
    # AWS Resource Names
    DYNAMODB_TABLE_NAME: str = "GameData"
    TEAM_STATS_TABLE_NAME: str = "TeamStats"
    RATE_LIMITS_TABLE_NAME: str = "RateLimits"
    S3_BUCKET_NAME: str = "soccer-analytics-pdfs"
    
    # Rate Limiting
    GLOBAL_RATE_LIMIT: int = 10  # queries per minute
    RATE_LIMIT_WINDOW: int = 60  # seconds
    
    # Cost Control
    DEFAULT_BUDGET_LIMIT: float = 50.0  # USD per month
    BUDGET_ALERT_THRESHOLDS: list = [50, 80, 100]  # percentage thresholds
    
    # Processing Configuration
    PDF_MAX_SIZE_MB: int = 10
    LAMBDA_TIMEOUT_SECONDS: int = 900  # 15 minutes
    LAMBDA_MEMORY_MB: int = 3008
    
    # Environment-based overrides (credentials and sensitive data)
    @property
    def aws_region(self) -> str:
        return os.getenv('AWS_REGION', 'us-east-1')
    
    @property
    def budget_limit(self) -> float:
        return float(os.getenv('BUDGET_LIMIT', self.DEFAULT_BUDGET_LIMIT))
    
    @property
    def rate_limit(self) -> int:
        return int(os.getenv('RATE_LIMIT', self.GLOBAL_RATE_LIMIT))
    
    @property
    def emergency_stop(self) -> bool:
        return os.getenv('EMERGENCY_STOP', 'false').lower() == 'true'
    
    @property
    def admin_email(self) -> Optional[str]:
        return os.getenv('ADMIN_EMAIL')
    
    # CDK Context Variables
    @classmethod
    def from_cdk_context(cls, context: dict):
        """Create config from CDK context variables"""
        config = cls()
        config.DEFAULT_BUDGET_LIMIT = context.get('budget-limit', config.DEFAULT_BUDGET_LIMIT)
        config.GLOBAL_RATE_LIMIT = context.get('rate-limit', config.GLOBAL_RATE_LIMIT)
        config.DEFAULT_LLM_PROVIDER = context.get('llm-provider', config.DEFAULT_LLM_PROVIDER)
        return config
```

### Local Testing Configuration

```python
# local_config.py - for development and testing
from config import Config
import os

class LocalConfig(Config):
    """Extended configuration for local development"""
    
    # Local testing endpoints
    LOCAL_DYNAMODB_ENDPOINT: str = "http://localhost:8000"
    LOCAL_S3_ENDPOINT: str = "http://localhost:9000"
    
    # Test data paths
    SAMPLE_PDF_PATH: str = "data/samples/sample-schedule.pdf"
    TEST_OUTPUT_DIR: str = "test_output"
    
    # Mock AWS services for local testing
    USE_LOCAL_AWS: bool = True
    
    def __init__(self):
        super().__init__()
        # Override for local development
        if os.getenv('ENVIRONMENT') == 'local':
            self.DYNAMODB_TABLE_NAME = "GameData-Local"
            self.S3_BUCKET_NAME = "soccer-analytics-local"
```

## Components and Interfaces

### 1. AgentCore Runtime with Strands Framework

**Purpose**: Core AI agent for soccer analytics using Strands framework

**Implementation**:
```python
from strands import Agent
from strands.models import BedrockModel
import json
import datetime
from config import Config

class SoccerAnalyticsAgent:
    def __init__(self, llm_provider=None):
        self.config = Config()
        self.llm_provider = llm_provider or self.config.DEFAULT_LLM_PROVIDER
        self.model = self._get_model_instance(self.llm_provider)
        self.agent = Agent(
            model=self.model,
            system_prompt=self.config.SOCCER_ANALYST_SYSTEM_PROMPT
        )
    
    def _get_model_instance(self, provider: str):
        """Get Bedrock Claude Sonnet 4.5 model instance"""
        return BedrockModel(
            model_id="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
            temperature=0.0,
            max_tokens=5000,
            # Uses AWS SSO credentials for Bedrock access
        )
    
    def analyze_query(self, user_query: str, games_data: list) -> dict:
        formatted_input = f"""
        Current Time: {datetime.datetime.now().isoformat()}
        Game Data: {json.dumps(games_data, indent=2)}
        User Query: "{user_query}"
        """
        
        result = self.agent(formatted_input)
        return self._parse_response(result)
```

**CDK Implementation**:
```python
from aws_cdk import (
    aws_bedrock_agentcore as agentcore,
    aws_iam as iam,
    aws_ecr as ecr,
    aws_lambda as lambda_,
    Duration
)

class AgentCoreConstruct(Construct):
    def __init__(self, scope, construct_id, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        
        # ECR Repository for agent container
        self.ecr_repo = ecr.Repository(
            self, "AgentRepository",
            repository_name="soccer-analytics-agent",
            removal_policy=RemovalPolicy.DESTROY
        )
        
        # Execution role for AgentCore Runtime
        self.execution_role = iam.Role(
            self, "AgentCoreExecutionRole",
            assumed_by=iam.ServicePrincipal("bedrock-agentcore.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSBedrockAgentCoreRuntimeRole"
                )
            ]
        )
        
        # AgentCore Runtime
        self.agent_runtime = agentcore.CfnAgentRuntime(
            self, "SoccerAnalyticsAgentRuntime",
            agent_runtime_name="soccer-analytics-agent",
            execution_role_arn=self.execution_role.role_arn,
            container_image_uri=f"{self.ecr_repo.repository_uri}:latest",
            timeout_in_seconds=300,
            memory_mb=2048
        )
```

**Interfaces**:
- **Input**: JSON payload with user query and context
- **Output**: Structured analytics response with predictions and insights
- **Authentication**: AWS IAM temporary credentials from Cognito Identity Pool

### 2. PDF Processing with LLM Vision

**Purpose**: Extract structured game data from PDF schedules using Claude Sonnet 4.5's native PDF reading capabilities

**Implementation**:
```python
import boto3
import json
import base64
from config import Config

class PDFProcessor:
    def __init__(self):
        self.config = Config()
        self.bedrock = boto3.client('bedrock-runtime')
        self.dynamodb = boto3.resource('dynamodb')
        self.table = self.dynamodb.Table(self.config.DYNAMODB_TABLE_NAME)
    
    def process_pdf(self, s3_bucket: str, s3_key: str) -> list:
        """Main processing function - can be called from Lambda or locally"""
        # Download PDF from S3
        pdf_bytes = self._download_from_s3(s3_bucket, s3_key)
        
        # Process PDF directly with Claude Sonnet 4.5
        games = self._extract_games_from_pdf(pdf_bytes)
        
        # Store in DynamoDB
        self._store_games(games)
        return games
    
    def extract_game_info(self, pdf_file_buffer: bytes) -> list:
        """Local testing function - extract games from PDF buffer"""
        return self._extract_games_from_pdf(pdf_file_buffer)
    
    def upload_pdf(self, file_path: str) -> list:
        """Local testing function - upload and process PDF"""
        with open(file_path, 'rb') as f:
            pdf_bytes = f.read()
        
        # Upload to S3 for testing
        s3_client = boto3.client('s3')
        s3_client.put_object(
            Bucket=self.config.S3_BUCKET_NAME,
            Key=f"test/{file_path.split('/')[-1]}",
            Body=pdf_bytes
        )
        
        return self.extract_game_info(pdf_bytes)
    
    def _extract_games_from_pdf(self, pdf_bytes: bytes) -> list:
        """Use Bedrock Claude Sonnet 4.5 to directly read PDF and extract game data"""
        # Convert PDF to base64
        pdf_b64 = base64.b64encode(pdf_bytes).decode('utf-8')
        
        # Claude Sonnet 4.5 prompt for PDF extraction
        prompt = """
        Extract soccer game data from this PDF schedule.
        Return a JSON array with this exact structure:
        [
            {
                "date": "Saturday, September 06, 2025",
                "id": "9158",
                "time": "10:50AM PDT",
                "home_team": "FC Premier (CA) B2014 HB - Black",
                "away_team": "Strikers FC Irvine 2014 Faye",
                "result": "4-4",
                "location": "Marina High School - Field SS1 9v9 Edinger"
            }
        ]
        Use empty string for result if game not played yet.
        Extract ALL games from ALL pages in the PDF.
        """
        
        # Call Bedrock with Claude Sonnet 4.5
        response = self.bedrock.invoke_model(
            modelId="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 8000,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "document",
                                "source": {
                                    "type": "base64",
                                    "media_type": "application/pdf",
                                    "data": pdf_b64
                                }
                            }
                        ]
                    }
                ]
            })
        )
        
        result = json.loads(response['body'].read())
        return json.loads(result['content'][0]['text'])
```

**CDK Implementation**:
```python
class PDFProcessingConstruct(Construct):
    def __init__(self, scope, construct_id, s3_bucket, dynamodb_table, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        
        # Lambda function for PDF processing
        self.pdf_processor = lambda_.Function(
            self, "PDFProcessor",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="pdf_processor.handler",
            code=lambda_.Code.from_asset("lambda/pdf_processor"),
            timeout=Duration.minutes(15),
            memory_size=3008,
            environment={
                "DYNAMODB_TABLE": dynamodb_table.table_name,
                "S3_BUCKET": s3_bucket.bucket_name
            }
        )
        
        # Grant permissions
        s3_bucket.grant_read(self.pdf_processor)
        dynamodb_table.grant_write_data(self.pdf_processor)
        
        # Bedrock permissions
        self.pdf_processor.add_to_role_policy(
            iam.PolicyStatement(
                actions=["bedrock:InvokeModel"],
                resources=["arn:aws:bedrock:*::foundation-model/anthropic.claude-*"]
            )
        )
        
        # S3 trigger
        s3_bucket.add_event_notification(
            s3.EventType.OBJECT_CREATED,
            s3n.LambdaDestination(self.pdf_processor),
            s3.NotificationKeyFilter(suffix=".pdf")
        )
```

### 3. Streamlit Web Interface

**Purpose**: Mobile-friendly web chat interface with Cognito authentication

**Implementation**:
```python
import streamlit as st
import boto3
from botocore.exceptions import ClientError
import json

class StreamlitChatApp:
    def __init__(self):
        self.setup_page_config()
        self.initialize_session_state()
    
    def setup_page_config(self):
        st.set_page_config(
            page_title="Soccer Analytics AI",
            page_icon="⚽",
            layout="wide",
            initial_sidebar_state="collapsed"
        )
    
    def initialize_session_state(self):
        if 'authenticated' not in st.session_state:
            st.session_state.authenticated = False
        if 'messages' not in st.session_state:
            st.session_state.messages = []
        if 'aws_credentials' not in st.session_state:
            st.session_state.aws_credentials = None
    
    def authenticate_user(self):
        if not st.session_state.authenticated:
            with st.form("login_form"):
                st.subheader("Login to Soccer Analytics AI")
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Login")
                
                if submit and username and password:
                    try:
                        # Authenticate with Cognito
                        credentials = self._cognito_auth(username, password)
                        st.session_state.authenticated = True
                        st.session_state.aws_credentials = credentials
                        st.rerun()
                    except Exception as e:
                        st.error(f"Authentication failed: {str(e)}")
    
    def chat_interface(self):
        st.title("⚽ Soccer Analytics AI")
        
        # Display chat messages
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # Chat input
        if prompt := st.chat_input("Ask about soccer analytics..."):
            # Add user message
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Get AI response
            with st.chat_message("assistant"):
                with st.spinner("Analyzing..."):
                    response = self._get_ai_response(prompt)
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
    
    def _get_ai_response(self, query: str) -> str:
        try:
            # Use AWS credentials to call AgentCore Runtime
            client = boto3.client(
                'bedrock-agentcore',
                aws_access_key_id=st.session_state.aws_credentials['AccessKeyId'],
                aws_secret_access_key=st.session_state.aws_credentials['SecretAccessKey'],
                aws_session_token=st.session_state.aws_credentials['SessionToken']
            )
            
            response = client.invoke_agent_runtime(
                agentRuntimeArn=st.secrets["AGENT_RUNTIME_ARN"],
                payload=json.dumps({"query": query}).encode()
            )
            
            # Process response
            content = []
            for chunk in response.get("response", []):
                content.append(chunk.decode('utf-8'))
            
            return json.loads(''.join(content))['result']
            
        except Exception as e:
            return f"Sorry, I encountered an error: {str(e)}"

def main():
    app = StreamlitChatApp()
    
    if not st.session_state.authenticated:
        app.authenticate_user()
    else:
        app.chat_interface()

if __name__ == "__main__":
    main()
```

### 4. Cost Control and Kill Switch System

**Purpose**: Comprehensive cost monitoring and automatic shutdown capabilities

**Implementation**:
```python
class CostControlConstruct(Construct):
    def __init__(self, scope, construct_id, agent_runtime, lambda_functions, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        
        # Budget configuration
        budget_limit = self.node.try_get_context("budget_limit") or 50
        
        # AWS Budget
        self.budget = budgets.CfnBudget(
            self, "SoccerAnalyticsBudget",
            budget={
                "budgetName": "soccer-analytics-budget",
                "budgetLimit": {
                    "amount": str(budget_limit),
                    "unit": "USD"
                },
                "timeUnit": "MONTHLY",
                "budgetType": "COST"
            },
            notifications_with_subscribers=[
                {
                    "notification": {
                        "notificationType": "ACTUAL",
                        "comparisonOperator": "GREATER_THAN",
                        "threshold": 50
                    },
                    "subscribers": [
                        {
                            "subscriptionType": "EMAIL",
                            "address": "admin@example.com"
                        }
                    ]
                },
                {
                    "notification": {
                        "notificationType": "ACTUAL",
                        "comparisonOperator": "GREATER_THAN",
                        "threshold": 80
                    },
                    "subscribers": [
                        {
                            "subscriptionType": "EMAIL",
                            "address": "admin@example.com"
                        }
                    ]
                },
                {
                    "notification": {
                        "notificationType": "ACTUAL",
                        "comparisonOperator": "GREATER_THAN",
                        "threshold": 100
                    },
                    "subscribers": [
                        {
                            "subscriptionType": "EMAIL",
                            "address": "admin@example.com"
                        }
                    ]
                }
            ]
        )
        
        # Kill Switch Lambda
        self.kill_switch = lambda_.Function(
            self, "KillSwitchFunction",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="kill_switch.handler",
            code=lambda_.Code.from_asset("lambda/kill_switch"),
            timeout=Duration.minutes(5),
            environment={
                "AGENT_RUNTIME_ARN": agent_runtime.attr_agent_runtime_arn
            }
        )
        
        # Grant permissions to stop services
        self.kill_switch.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock-agentcore:StopAgentRuntime",
                    "lambda:UpdateFunctionConfiguration"
                ],
                resources=["*"]
            )
        )
        
        # CloudWatch alarm for budget breach
        budget_alarm = cloudwatch.Alarm(
            self, "BudgetBreachAlarm",
            metric=cloudwatch.Metric(
                namespace="AWS/Billing",
                metric_name="EstimatedCharges",
                dimensions_map={"Currency": "USD"}
            ),
            threshold=budget_limit,
            evaluation_periods=1
        )
        
        # SNS topic for alerts
        alert_topic = sns.Topic(self, "CostAlerts")
        budget_alarm.add_alarm_action(
            cloudwatch_actions.SnsAction(alert_topic)
        )
        
        # Lambda subscription to SNS for automatic kill switch
        alert_topic.add_subscription(
            sns_subscriptions.LambdaSubscription(self.kill_switch)
        )

### 5. Manual Testing Interface

**Purpose**: Enable local and command-line testing of core functions

**Implementation**:
```python
# test_interface.py - Manual testing interface
import json
import sys
from pathlib import Path
from pdf_processor import PDFProcessor
from soccer_agent import SoccerAnalyticsAgent
from config import LocalConfig

class TestInterface:
    def __init__(self):
        self.config = LocalConfig()
        self.pdf_processor = PDFProcessor()
        self.agent = SoccerAnalyticsAgent()
    
    def test_pdf_upload(self, file_path: str):
        """Test PDF upload and processing"""
        print(f"Processing PDF: {file_path}")
        try:
            games = self.pdf_processor.upload_pdf(file_path)
            print(f"Extracted {len(games)} games:")
            for game in games[:3]:  # Show first 3 games
                print(f"  {game['date']}: {game['home_team']} vs {game['away_team']}")
            return games
        except Exception as e:
            print(f"Error processing PDF: {e}")
            return []
    
    def test_extract_game_info(self, pdf_path: str):
        """Test game extraction from PDF buffer"""
        print(f"Extracting game info from: {pdf_path}")
        try:
            with open(pdf_path, 'rb') as f:
                pdf_buffer = f.read()
            
            games = self.pdf_processor.extract_game_info(pdf_buffer)
            print(f"Extracted {len(games)} games")
            
            # Save to JSON for inspection
            output_path = Path(self.config.TEST_OUTPUT_DIR) / "extracted_games.json"
            output_path.parent.mkdir(exist_ok=True)
            
            with open(output_path, 'w') as f:
                json.dump(games, f, indent=2)
            
            print(f"Results saved to: {output_path}")
            return games
            
        except Exception as e:
            print(f"Error extracting games: {e}")
            return []
    
    def test_agent_query(self, query: str, games_data: list = None):
        """Test agent with sample query"""
        if games_data is None:
            # Load sample data
            sample_path = Path(self.config.TEST_OUTPUT_DIR) / "extracted_games.json"
            if sample_path.exists():
                with open(sample_path) as f:
                    games_data = json.load(f)
            else:
                print("No sample data found. Run extract_game_info first.")
                return None
        
        print(f"Testing query: {query}")
        try:
            result = self.agent.analyze_query(query, games_data)
            print("Agent Response:")
            print(result)
            return result
        except Exception as e:
            print(f"Error querying agent: {e}")
            return None

# Command-line interface
def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python test_interface.py upload <pdf_path>")
        print("  python test_interface.py extract <pdf_path>")
        print("  python test_interface.py query '<query_text>'")
        return
    
    interface = TestInterface()
    command = sys.argv[1]
    
    if command == "upload" and len(sys.argv) > 2:
        interface.test_pdf_upload(sys.argv[2])
    elif command == "extract" and len(sys.argv) > 2:
        interface.test_extract_game_info(sys.argv[2])
    elif command == "query" and len(sys.argv) > 2:
        interface.test_agent_query(sys.argv[2])
    else:
        print("Invalid command or missing arguments")

if __name__ == "__main__":
    main()
```

**Manual Testing Interface**:
```python
# Command-line testing interface
# Located in scripts/manual_test.py

class ManualTestInterface:
    """Comprehensive testing interface for local development"""
    
    def extract_games(self, pdf_path: str) -> List[dict]:
        """Extract games from PDF and store in DynamoDB"""
        processor = PDFProcessor()
        games = processor.extract_games_from_pdf_path(pdf_path)
        timestamp = self.data_manager.store_games_data(games)
        return games
    
    def query_agent(self, query: str) -> Dict:
        """Query the soccer analytics agent"""
        agent = SoccerAnalyticsAgent()
        result = agent.analyze_query(query)
        return result
    
    def show_data(self):
        """Display current game data from DynamoDB"""
        games = self.data_manager.get_latest_games_data()
        # Display summary and sample games
```

**Usage Examples**:
```bash
# Local testing commands
uv run python scripts/manual_test.py extract data/samples/sample-schedule.pdf
uv run python scripts/manual_test.py query "predict next Culture FC vs LBFC game"
uv run python scripts/manual_test.py show-data
uv run python scripts/manual_test.py test-all data/samples/sample-schedule.pdf

# S3 upload for Lambda trigger testing
BUCKET_NAME=$(cat cdk-outputs.json | grep -o '"PdfBucketName": "[^"]*"' | cut -d'"' -f4)
aws s3 cp data/samples/sample-schedule.pdf s3://$BUCKET_NAME/sample-schedule-$(date +%s).pdf
```
```

## Data Models

### Game Data Model (DynamoDB) - SIMPLIFIED FOR POC

**Table Name**: `GameData`

**Primary Key**: 
- Partition Key: `pk` (String) - Always "GAMES"
- Sort Key: `ingestion_date` (String) - PDT timestamp of PDF upload

**Attributes**:
```python
{
    "pk": "GAMES",
    "ingestion_date": "2025-01-01T12:00:00-08:00",  # PDT timezone
    "games_data": [
        {
            "date": "Saturday, September 06, 2025",
            "time": "10:50AM PDT",
            "home_team": "FC Premier (CA) B2014 HB - Black",
            "away_team": "Strikers FC Irvine 2014 Faye",
            "result": "4-4",
            "location": "Marina High School - Field SS1 9v9 Edinger"
        },
        {
            "date": "Sunday, October 05, 2025",
            "time": "12:25PM PDT",
            "home_team": "Culture FC B14 Blue",
            "away_team": "Laguna Beach Football Club LBFC B14 Black",
            "result": "",
            "location": "La Quinta High School - JV"
        }
        # ... complete games list as raw JSON
    ]
}cket/schedule.pdf"
}
```

**Global Secondary Indexes**: None needed - simple single-item retrieval

**Data Access Pattern**:
- **Latest Data**: Query with `data_type="games"` and latest `version`
- **Historical Data**: Query specific version for rollback capability
- **LLM Processing**: Pass entire `games_data` array directly to agent

### Rate Limiting Model (DynamoDB)

**Table Name**: `RateLimits`

**Primary Key**: `limit_key` (String) - "global" for global limits

**Attributes**:
```python
{
    "limit_key": "global",
    "current_count": 7,
    "limit": 10,
    "window_start": "2025-01-01T12:00:00Z",
    "ttl": 1704110460  # Unix timestamp for auto-cleanup
}
```

## Error Handling

### 1. PDF Processing Errors

**Error Types**:
- Invalid PDF format
- LLM vision processing failures
- Data extraction inconsistencies
- DynamoDB write failures

**Handling Strategy**:
```python
class PDFProcessingError(Exception):
    pass

def process_pdf_with_retry(s3_bucket: str, s3_key: str, max_retries: int = 3):
    for attempt in range(max_retries):
        try:
            return process_pdf(s3_bucket, s3_key)
        except PDFProcessingError as e:
            if attempt == max_retries - 1:
                # Log error and send notification
                logger.error(f"PDF processing failed after {max_retries} attempts: {e}")
                send_admin_notification(f"PDF processing failed: {s3_key}")
                raise
            else:
                logger.warning(f"PDF processing attempt {attempt + 1} failed, retrying: {e}")
                time.sleep(2 ** attempt)  # Exponential backoff
```

### 2. AgentCore Runtime Errors

**Error Types**:
- Authentication failures
- Timeout errors
- Rate limiting
- Model unavailability

**Handling Strategy**:
```python
def invoke_agent_with_fallback(query: str, max_retries: int = 2):
    for attempt in range(max_retries):
        try:
            return invoke_agent_runtime(query)
        except ClientError as e:
            error_code = e.response['Error']['Code']
            
            if error_code == 'ThrottlingException':
                return {"error": "Rate limit exceeded. Please try again in a moment."}
            elif error_code == 'UnauthorizedOperation':
                return {"error": "Authentication failed. Please log in again."}
            elif attempt == max_retries - 1:
                return {"error": "Service temporarily unavailable. Please try again later."}
            else:
                time.sleep(1)
```

### 3. Cost Control Errors

**Error Types**:
- Budget API failures
- Kill switch execution errors
- Service stop failures

**Handling Strategy**:
```python
def emergency_shutdown():
    errors = []
    
    # Stop AgentCore Runtime
    try:
        stop_agent_runtime()
    except Exception as e:
        errors.append(f"Failed to stop AgentCore: {e}")
    
    # Disable Lambda functions
    try:
        disable_lambda_functions()
    except Exception as e:
        errors.append(f"Failed to disable Lambda: {e}")
    
    # Send notification
    if errors:
        send_admin_notification(f"Partial shutdown completed with errors: {errors}")
    else:
        send_admin_notification("Emergency shutdown completed successfully")
```

## Testing Strategy

### 1. Unit Testing

**Components to Test**:
- PDF processing functions
- Data extraction and validation
- Agent response parsing
- Cost calculation logic

**Example Test**:
```python
import pytest
from unittest.mock import Mock, patch

class TestPDFProcessor:
    def test_extract_games_from_valid_pdf(self):
        processor = PDFProcessor()
        
        with patch('boto3.client') as mock_bedrock:
            mock_bedrock.return_value.invoke_model.return_value = {
                'body': Mock(read=lambda: json.dumps({
                    'content': [{'text': '[{"date": "Saturday, September 06, 2025", "id": "9158"}]'}]
                }))
            }
            
            result = processor._extract_games_from_image(Mock())
            
            assert len(result) == 1
            assert result[0]['date'] == "Saturday, September 06, 2025"
            assert result[0]['id'] == "9158"
    
    def test_handle_invalid_pdf_format(self):
        processor = PDFProcessor()
        
        with pytest.raises(PDFProcessingError):
            processor.process_pdf("bucket", "invalid.txt")
```

### 2. Integration Testing

**Test Scenarios**:
- End-to-end PDF processing pipeline
- Authentication flow with Cognito
- AgentCore Runtime invocation
- Cost control triggers

**Example Integration Test**:
```python
class TestIntegration:
    @pytest.mark.integration
    def test_pdf_to_analytics_pipeline(self):
        # Upload test PDF
        s3_client.upload_file("test_schedule.pdf", "test-bucket", "schedule.pdf")
        
        # Wait for processing
        time.sleep(30)
        
        # Verify data in DynamoDB
        response = dynamodb.scan(TableName="GameData")
        assert len(response['Items']) > 0
        
        # Test agent query
        agent_response = invoke_agent("predict next Culture FC game")
        assert "Culture FC" in agent_response['result']
```

### 3. Load Testing

**Test Scenarios**:
- Concurrent user authentication
- Multiple simultaneous agent queries
- Rate limiting behavior
- Cost control under load

**Example Load Test**:
```python
import asyncio
import aiohttp

async def test_concurrent_queries():
    async with aiohttp.ClientSession() as session:
        tasks = []
        for i in range(20):  # Exceed rate limit
            task = session.post(
                "https://api.example.com/query",
                json={"query": f"test query {i}"}
            )
            tasks.append(task)
        
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Verify rate limiting
        rate_limited = sum(1 for r in responses if r.status == 429)
        assert rate_limited > 0
```

### 4. Cost Testing

**Test Scenarios**:
- Budget threshold triggers
- Kill switch activation
- Service recovery after shutdown

**Example Cost Test**:
```python
def test_budget_kill_switch():
    # Simulate budget breach
    trigger_budget_alarm()
    
    # Wait for kill switch
    time.sleep(60)
    
    # Verify services are stopped
    assert is_agent_runtime_stopped()
    assert are_lambda_functions_disabled()
    
    # Test recovery
    enable_services()
    assert is_agent_runtime_running()
```

This comprehensive design provides a robust, cost-controlled, and scalable architecture for the soccer analytics AI agent, with clear implementation paths for all components and thorough error handling and testing strategies.