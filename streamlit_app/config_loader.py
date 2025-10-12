"""
Configuration loader for Streamlit app.

Loads configuration from multiple sources in priority order:
1. Environment variables (highest priority)
2. CDK outputs file (cdk-outputs.json)
3. AgentCore details file (agentcore/agent_details.json)
4. .env file (lowest priority)

This allows the app to work both locally and on AWS Amplify.
"""

import os
import json
from pathlib import Path
from typing import Dict, Optional
from dotenv import load_dotenv


class ConfigLoader:
    """Load configuration from multiple sources."""

    def __init__(self):
        """Initialize configuration loader."""
        # Load .env file first (lowest priority)
        load_dotenv()

        # Paths to configuration files
        self.project_root = Path(__file__).parent.parent
        self.cdk_outputs_path = self.project_root / "cdk-outputs.json"
        self.agentcore_details_path = (
            self.project_root / "agentcore" / "agent_details.json"
        )

    def load_cdk_outputs(self) -> Optional[Dict]:
        """Load CDK outputs from cdk-outputs.json."""
        if not self.cdk_outputs_path.exists():
            return None

        try:
            with open(self.cdk_outputs_path, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load CDK outputs: {e}")
            return None

    def load_agentcore_details(self) -> Optional[Dict]:
        """Load AgentCore details from agent_details.json."""
        if not self.agentcore_details_path.exists():
            return None

        try:
            with open(self.agentcore_details_path, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load AgentCore details: {e}")
            return None

    def extract_cognito_from_cdk(self, cdk_outputs: Dict) -> Dict[str, Optional[str]]:
        """
        Extract Cognito configuration from CDK outputs.

        CDK outputs structure:
        {
            "soccer-analytics-dev-{developer}-main": {
                "UserPoolId": "...",
                "UserPoolClientId": "...",
                "IdentityPoolId": "..."
            }
        }
        """
        cognito_config = {
            "user_pool_id": None,
            "client_id": None,
            "identity_pool_id": None,
        }

        if not cdk_outputs:
            return cognito_config

        # Find the main stack (contains "main" in the name)
        for stack_name, outputs in cdk_outputs.items():
            if "main" in stack_name.lower():
                # Try both naming conventions
                cognito_config["user_pool_id"] = outputs.get(
                    "UserPoolId"
                ) or outputs.get("CognitoUserPoolId")
                cognito_config["client_id"] = outputs.get(
                    "UserPoolClientId"
                ) or outputs.get("CognitoClientId")
                cognito_config["identity_pool_id"] = outputs.get(
                    "IdentityPoolId"
                ) or outputs.get("CognitoIdentityPoolId")
                break

        return cognito_config

    def extract_agent_arn_from_agentcore(
        self, agentcore_details: Dict
    ) -> Optional[str]:
        """
        Extract Agent Runtime ARN from agentcore details.

        AgentCore details structure:
        {
            "arn": "arn:aws:bedrock:us-east-1:...:agent-runtime/...",
            "agent_id": "...",
            ...
        }
        """
        if not agentcore_details:
            return None

        # Get the full ARN
        full_arn = agentcore_details.get("arn")
        if not full_arn:
            return None

        # Extract the runtime ARN (without /runtime-endpoint/DEFAULT)
        if "/runtime-endpoint/" in full_arn:
            return full_arn.split("/runtime-endpoint/")[0]

        return full_arn

    def get_config(self) -> Dict[str, Optional[str]]:
        """
        Get complete configuration from all sources.

        Priority order:
        1. Environment variables
        2. CDK outputs file
        3. AgentCore details file
        4. .env file (already loaded)

        Returns:
            Dictionary with configuration values
        """
        config = {
            "cognito_user_pool_id": None,
            "cognito_client_id": None,
            "cognito_identity_pool_id": None,
            "agent_runtime_arn": None,
            "aws_region": "us-east-1",  # Default
        }

        # Load from files
        cdk_outputs = self.load_cdk_outputs()
        agentcore_details = self.load_agentcore_details()

        # Extract Cognito config from CDK outputs
        if cdk_outputs:
            cognito_config = self.extract_cognito_from_cdk(cdk_outputs)
            if cognito_config["user_pool_id"]:
                config["cognito_user_pool_id"] = cognito_config["user_pool_id"]
            if cognito_config["client_id"]:
                config["cognito_client_id"] = cognito_config["client_id"]
            if cognito_config["identity_pool_id"]:
                config["cognito_identity_pool_id"] = cognito_config["identity_pool_id"]

        # Extract Agent ARN from AgentCore details
        if agentcore_details:
            agent_arn = self.extract_agent_arn_from_agentcore(agentcore_details)
            if agent_arn:
                config["agent_runtime_arn"] = agent_arn

        # Override with environment variables (highest priority)
        config["cognito_user_pool_id"] = os.getenv(
            "COGNITO_USER_POOL_ID", config["cognito_user_pool_id"]
        )
        config["cognito_client_id"] = os.getenv(
            "COGNITO_CLIENT_ID", config["cognito_client_id"]
        )
        config["cognito_identity_pool_id"] = os.getenv(
            "COGNITO_IDENTITY_POOL_ID", config["cognito_identity_pool_id"]
        )
        config["agent_runtime_arn"] = os.getenv(
            "AGENT_RUNTIME_ARN", config["agent_runtime_arn"]
        )
        # Support both AWS_REGION (local) and APP_AWS_REGION (Amplify)
        config["aws_region"] = os.getenv("AWS_REGION") or os.getenv("APP_AWS_REGION") or config["aws_region"]

        return config

    def validate_config(self, config: Dict[str, Optional[str]]) -> tuple[bool, list]:
        """
        Validate that all required configuration is present.

        Returns:
            Tuple of (is_valid, missing_keys)
        """
        required_keys = [
            "cognito_user_pool_id",
            "cognito_client_id",
            "cognito_identity_pool_id",
            "agent_runtime_arn",
        ]

        missing = [key for key in required_keys if not config.get(key)]
        return len(missing) == 0, missing

    def print_config_sources(self, config: Dict[str, Optional[str]]):
        """Print where configuration values are coming from (for debugging)."""
        print("📋 Configuration Sources:")
        print("=" * 60)

        # Check CDK outputs
        cdk_exists = self.cdk_outputs_path.exists()
        print(f"CDK Outputs: {'✅ Found' if cdk_exists else '❌ Not found'}")
        if cdk_exists:
            print(f"  Path: {self.cdk_outputs_path}")

        # Check AgentCore details
        agentcore_exists = self.agentcore_details_path.exists()
        print(
            f"AgentCore Details: {'✅ Found' if agentcore_exists else '❌ Not found'}"
        )
        if agentcore_exists:
            print(f"  Path: {self.agentcore_details_path}")

        # Check environment variables
        env_vars = [
            "COGNITO_USER_POOL_ID",
            "COGNITO_CLIENT_ID",
            "COGNITO_IDENTITY_POOL_ID",
            "AGENT_RUNTIME_ARN",
        ]
        env_set = [var for var in env_vars if os.getenv(var)]
        print(f"Environment Variables: {len(env_set)}/{len(env_vars)} set")
        for var in env_set:
            print(f"  ✅ {var}")

        print("\n📝 Final Configuration:")
        print("=" * 60)
        for key, value in config.items():
            if value:
                # Mask sensitive values
                if "pool" in key or "client" in key:
                    masked = value[:10] + "..." if len(value) > 10 else value
                    print(f"✅ {key}: {masked}")
                else:
                    print(f"✅ {key}: {value}")
            else:
                print(f"❌ {key}: Not set")
        print("=" * 60)


def load_config() -> Dict[str, Optional[str]]:
    """
    Convenience function to load configuration.

    Returns:
        Configuration dictionary

    Raises:
        ValueError: If required configuration is missing
    """
    loader = ConfigLoader()
    config = loader.get_config()

    is_valid, missing = loader.validate_config(config)
    if not is_valid:
        raise ValueError(
            f"Missing required configuration: {', '.join(missing)}\n\n"
            "Configuration can be provided via:\n"
            "1. Environment variables (COGNITO_USER_POOL_ID, etc.)\n"
            "2. CDK outputs file (cdk-outputs.json)\n"
            "3. AgentCore details file (agentcore/agent_details.json)\n"
            "4. .env file\n\n"
            "Run 'cdk deploy --all --outputs-file cdk-outputs.json' to generate CDK outputs.\n"
            "Run 'uv run python agentcore/deploy_agent.py' to deploy AgentCore."
        )

    return config


if __name__ == "__main__":
    """Test configuration loading."""
    print("🧪 Testing Configuration Loader")
    print("=" * 60)

    loader = ConfigLoader()
    config = loader.get_config()

    loader.print_config_sources(config)

    is_valid, missing = loader.validate_config(config)
    if is_valid:
        print("\n✅ Configuration is valid!")
    else:
        print(f"\n❌ Missing configuration: {', '.join(missing)}")
        print("\nTo fix:")
        print(
            "1. Deploy infrastructure: cdk deploy --all --outputs-file cdk-outputs.json"
        )
        print("2. Deploy AgentCore: uv run python agentcore/deploy_agent.py")
        print("3. Or set environment variables in .env file")
