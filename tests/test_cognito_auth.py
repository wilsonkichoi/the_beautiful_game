#!/usr/bin/env python3
"""
Manual Test Script for AWS Cognito Authentication

This script tests the complete Cognito authentication flow:
1. User authentication with username/password
2. Token validation
3. AWS credential exchange via Identity Pool
4. Token refresh
5. AgentCore Runtime access with temporary credentials

Prerequisites:
1. AWS SSO authentication: aws sso login --profile <your-profile>
2. Deployed CDK stack with Cognito resources
3. Test user created in Cognito User Pool

Setup Instructions:
1. Deploy the CDK stack: cd infrastructure && cdk deploy
2. Create a test user:
   aws cognito-idp admin-create-user \
     --user-pool-id <USER_POOL_ID> \
     --username testuser \
     --temporary-password TempPass123! \
     --user-attributes Name=email,Value=test@example.com \
     --profile <your-profile>

3. Set permanent password (first login):
   aws cognito-idp admin-set-user-password \
     --user-pool-id <USER_POOL_ID> \
     --username testuser \
     --password TestPass123! \
     --permanent \
     --profile <your-profile>

4. Run this test: uv run python tests/test_cognito_auth.py

Environment Variables (set these or use command line args):
- COGNITO_USER_POOL_ID: User Pool ID from CDK output
- COGNITO_CLIENT_ID: Client ID from CDK output
- COGNITO_IDENTITY_POOL_ID: Identity Pool ID from CDK output
- AWS_REGION: AWS region (default: us-east-1)
"""

import sys
import os
import argparse
import json
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from cognito_auth import CognitoAuthenticator, SessionManager


def print_section(title: str):
    """Print a formatted section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_success(message: str):
    """Print a success message."""
    print(f"✅ {message}")


def print_error(message: str):
    """Print an error message."""
    print(f"❌ {message}")


def print_info(message: str):
    """Print an info message."""
    print(f"ℹ️  {message}")


def test_authentication(
    authenticator: CognitoAuthenticator, username: str, password: str
):
    """Test user authentication."""
    print_section("Test 1: User Authentication")

    try:
        auth_data = authenticator.authenticate(username, password)
        print_success("Authentication successful!")
        print_info(f"Username: {auth_data['username']}")
        print_info(f"Token expires at: {auth_data['expires_at']}")
        print_info(f"ID Token (first 50 chars): {auth_data['id_token'][:50]}...")
        print_info(
            f"Access Token (first 50 chars): {auth_data['access_token'][:50]}..."
        )
        return auth_data
    except Exception as e:
        print_error(f"Authentication failed: {str(e)}")
        return None


def test_token_validation(authenticator: CognitoAuthenticator, access_token: str):
    """Test token validation."""
    print_section("Test 2: Token Validation")

    try:
        is_valid = authenticator.validate_token(access_token)
        if is_valid:
            print_success("Token is valid!")
        else:
            print_error("Token is invalid!")
        return is_valid
    except Exception as e:
        print_error(f"Token validation failed: {str(e)}")
        return False


def test_user_info(authenticator: CognitoAuthenticator, access_token: str):
    """Test getting user information."""
    print_section("Test 3: Get User Information")

    try:
        user_info = authenticator.get_user_info(access_token)
        print_success("Retrieved user information!")
        print_info(f"Username: {user_info['username']}")
        print_info("User Attributes:")
        for key, value in user_info["attributes"].items():
            print(f"  - {key}: {value}")
        return user_info
    except Exception as e:
        print_error(f"Failed to get user info: {str(e)}")
        return None


def test_aws_credentials(authenticator: CognitoAuthenticator, id_token: str):
    """Test AWS credential exchange."""
    print_section("Test 4: AWS Credential Exchange")

    try:
        credentials = authenticator.get_aws_credentials(id_token)
        print_success("Successfully obtained AWS credentials!")
        print_info(f"Identity ID: {credentials['identity_id']}")
        print_info(
            f"Access Key ID: {credentials['access_key_id'][:20]}..."
        )
        print_info(f"Credentials expire at: {credentials['expiration']}")
        return credentials
    except Exception as e:
        print_error(f"Failed to get AWS credentials: {str(e)}")
        return None


def test_bedrock_access(credentials: dict):
    """Test Bedrock access with temporary credentials."""
    print_section("Test 5: Bedrock Access with Temporary Credentials")

    try:
        import boto3

        # Create Bedrock client with temporary credentials
        bedrock = boto3.client(
            "bedrock",
            region_name="us-east-1",
            aws_access_key_id=credentials["access_key_id"],
            aws_secret_access_key=credentials["secret_access_key"],
            aws_session_token=credentials["session_token"],
        )

        # List foundation models to verify access
        response = bedrock.list_foundation_models()
        print_success("Successfully accessed Bedrock with temporary credentials!")
        print_info(f"Found {len(response['modelSummaries'])} foundation models")

        # Check for Claude Sonnet 4.5
        claude_models = [
            m
            for m in response["modelSummaries"]
            if "claude-sonnet-4-5" in m["modelId"].lower()
        ]
        if claude_models:
            print_success(f"Found {len(claude_models)} Claude Sonnet 4.5 model(s)")
            for model in claude_models:
                print_info(f"  - {model['modelId']}")
        else:
            print_info("Claude Sonnet 4.5 not found in available models")

        return True
    except Exception as e:
        print_error(f"Bedrock access failed: {str(e)}")
        return False


def test_token_refresh(authenticator: CognitoAuthenticator, refresh_token: str):
    """Test token refresh."""
    print_section("Test 6: Token Refresh")

    try:
        new_tokens = authenticator.refresh_tokens(refresh_token)
        print_success("Successfully refreshed tokens!")
        print_info(f"New token expires at: {new_tokens['expires_at']}")
        print_info(f"New ID Token (first 50 chars): {new_tokens['id_token'][:50]}...")
        return new_tokens
    except Exception as e:
        print_error(f"Token refresh failed: {str(e)}")
        return None


def test_session_manager(
    authenticator: CognitoAuthenticator, username: str, password: str
):
    """Test session manager."""
    print_section("Test 7: Session Manager")

    try:
        session_manager = SessionManager(authenticator)

        # Login
        print_info("Logging in...")
        session_info = session_manager.login(username, password)
        print_success("Session created successfully!")
        print_info(f"Username: {session_info['username']}")
        print_info(f"Authenticated: {session_info['authenticated']}")

        # Check session validity
        print_info("Checking session validity...")
        is_valid = session_manager.is_session_valid()
        if is_valid:
            print_success("Session is valid!")
        else:
            print_error("Session is invalid!")

        # Get AWS credentials
        print_info("Getting AWS credentials from session...")
        credentials = session_manager.get_aws_credentials()
        if credentials:
            print_success("Retrieved AWS credentials from session!")
            print_info(f"Identity ID: {credentials['identity_id']}")
        else:
            print_error("Failed to get AWS credentials from session!")

        # Logout
        print_info("Logging out...")
        logout_success = session_manager.logout()
        if logout_success:
            print_success("Logged out successfully!")
        else:
            print_error("Logout failed!")

        return True
    except Exception as e:
        print_error(f"Session manager test failed: {str(e)}")
        return False


def main():
    """Main test function."""
    parser = argparse.ArgumentParser(
        description="Test AWS Cognito authentication flow"
    )
    parser.add_argument(
        "--user-pool-id",
        default=os.getenv("COGNITO_USER_POOL_ID"),
        help="Cognito User Pool ID",
    )
    parser.add_argument(
        "--client-id",
        default=os.getenv("COGNITO_CLIENT_ID"),
        help="Cognito Client ID",
    )
    parser.add_argument(
        "--identity-pool-id",
        default=os.getenv("COGNITO_IDENTITY_POOL_ID"),
        help="Cognito Identity Pool ID",
    )
    parser.add_argument(
        "--region", default=os.getenv("AWS_REGION", "us-east-1"), help="AWS region"
    )
    parser.add_argument("--username", default="testuser", help="Test username")
    parser.add_argument(
        "--password", default="TestPass123!", help="Test user password"
    )

    args = parser.parse_args()

    # Validate required arguments
    if not all([args.user_pool_id, args.client_id, args.identity_pool_id]):
        print_error("Missing required arguments!")
        print_info("Please provide:")
        print_info("  --user-pool-id or set COGNITO_USER_POOL_ID")
        print_info("  --client-id or set COGNITO_CLIENT_ID")
        print_info("  --identity-pool-id or set COGNITO_IDENTITY_POOL_ID")
        print_info("\nYou can get these values from CDK outputs:")
        print_info("  cd infrastructure && cdk deploy --outputs-file outputs.json")
        sys.exit(1)

    print_section("AWS Cognito Authentication Test Suite")
    print_info(f"User Pool ID: {args.user_pool_id}")
    print_info(f"Client ID: {args.client_id}")
    print_info(f"Identity Pool ID: {args.identity_pool_id}")
    print_info(f"Region: {args.region}")
    print_info(f"Test Username: {args.username}")

    # Create authenticator
    authenticator = CognitoAuthenticator(
        user_pool_id=args.user_pool_id,
        client_id=args.client_id,
        identity_pool_id=args.identity_pool_id,
        region=args.region,
    )

    # Run tests
    test_results = []

    # Test 1: Authentication
    auth_data = test_authentication(authenticator, args.username, args.password)
    test_results.append(("Authentication", auth_data is not None))

    if not auth_data:
        print_error("\nAuthentication failed. Cannot continue with remaining tests.")
        sys.exit(1)

    # Test 2: Token Validation
    is_valid = test_token_validation(authenticator, auth_data["access_token"])
    test_results.append(("Token Validation", is_valid))

    # Test 3: User Info
    user_info = test_user_info(authenticator, auth_data["access_token"])
    test_results.append(("Get User Info", user_info is not None))

    # Test 4: AWS Credentials
    credentials = test_aws_credentials(authenticator, auth_data["id_token"])
    test_results.append(("AWS Credential Exchange", credentials is not None))

    # Test 5: Bedrock Access
    if credentials:
        bedrock_access = test_bedrock_access(credentials)
        test_results.append(("Bedrock Access", bedrock_access))

    # Test 6: Token Refresh
    new_tokens = test_token_refresh(authenticator, auth_data["refresh_token"])
    test_results.append(("Token Refresh", new_tokens is not None))

    # Test 7: Session Manager
    session_test = test_session_manager(authenticator, args.username, args.password)
    test_results.append(("Session Manager", session_test))

    # Print summary
    print_section("Test Summary")
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)

    for test_name, result in test_results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print_success("\n🎉 All tests passed!")
        sys.exit(0)
    else:
        print_error(f"\n⚠️  {total - passed} test(s) failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
