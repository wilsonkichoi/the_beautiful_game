"""
AWS Cognito Authentication Module

This module provides authentication utilities for the Soccer Analytics AI Agent:
- User authentication with Cognito User Pool
- Token validation and refresh
- Temporary AWS credential exchange via Identity Pool
- Session management
"""

import boto3
import os
from typing import Dict, Optional
from datetime import datetime, timedelta


class CognitoAuthenticator:
    """Handles AWS Cognito authentication and credential management."""

    def __init__(
        self,
        user_pool_id: str,
        client_id: str,
        identity_pool_id: str,
        region: str = "us-east-1",
    ):
        """
        Initialize Cognito authenticator.

        Args:
            user_pool_id: Cognito User Pool ID
            client_id: Cognito User Pool Client ID
            identity_pool_id: Cognito Identity Pool ID
            region: AWS region (default: us-east-1)
        """
        self.user_pool_id = user_pool_id
        self.client_id = client_id
        self.identity_pool_id = identity_pool_id
        self.region = region

        # Initialize AWS clients
        self.cognito_idp = boto3.client("cognito-idp", region_name=region)
        self.cognito_identity = boto3.client("cognito-identity", region_name=region)

    def authenticate(self, username: str, password: str) -> Dict[str, any]:
        """
        Authenticate user with username and password.

        Args:
            username: User's username or email
            password: User's password

        Returns:
            Dictionary containing authentication tokens and user info

        Raises:
            Exception: If authentication fails
        """
        try:
            # Initiate authentication
            response = self.cognito_idp.initiate_auth(
                ClientId=self.client_id,
                AuthFlow="USER_PASSWORD_AUTH",
                AuthParameters={"USERNAME": username, "PASSWORD": password},
            )

            # Extract tokens
            auth_result = response["AuthenticationResult"]
            id_token = auth_result["IdToken"]
            access_token = auth_result["AccessToken"]
            refresh_token = auth_result["RefreshToken"]
            expires_in = auth_result["ExpiresIn"]

            # Calculate expiration time
            expires_at = datetime.now() + timedelta(seconds=expires_in)

            return {
                "id_token": id_token,
                "access_token": access_token,
                "refresh_token": refresh_token,
                "expires_in": expires_in,
                "expires_at": expires_at.isoformat(),
                "username": username,
            }

        except self.cognito_idp.exceptions.NotAuthorizedException:
            raise Exception("Invalid username or password")
        except self.cognito_idp.exceptions.UserNotFoundException:
            raise Exception("User not found")
        except Exception as e:
            raise Exception(f"Authentication failed: {str(e)}")

    def refresh_tokens(self, refresh_token: str) -> Dict[str, any]:
        """
        Refresh authentication tokens using refresh token.

        Args:
            refresh_token: Refresh token from previous authentication

        Returns:
            Dictionary containing new authentication tokens

        Raises:
            Exception: If token refresh fails
        """
        try:
            response = self.cognito_idp.initiate_auth(
                ClientId=self.client_id,
                AuthFlow="REFRESH_TOKEN_AUTH",
                AuthParameters={"REFRESH_TOKEN": refresh_token},
            )

            auth_result = response["AuthenticationResult"]
            id_token = auth_result["IdToken"]
            access_token = auth_result["AccessToken"]
            expires_in = auth_result["ExpiresIn"]

            expires_at = datetime.now() + timedelta(seconds=expires_in)

            return {
                "id_token": id_token,
                "access_token": access_token,
                "expires_in": expires_in,
                "expires_at": expires_at.isoformat(),
            }

        except Exception as e:
            raise Exception(f"Token refresh failed: {str(e)}")

    def get_aws_credentials(self, id_token: str) -> Dict[str, str]:
        """
        Exchange Cognito ID token for temporary AWS credentials.

        Args:
            id_token: Cognito ID token from authentication

        Returns:
            Dictionary containing temporary AWS credentials

        Raises:
            Exception: If credential exchange fails
        """
        try:
            # Get identity ID
            identity_response = self.cognito_identity.get_id(
                IdentityPoolId=self.identity_pool_id,
                Logins={
                    f"cognito-idp.{self.region}.amazonaws.com/{self.user_pool_id}": id_token
                },
            )

            identity_id = identity_response["IdentityId"]

            # Get temporary credentials
            credentials_response = self.cognito_identity.get_credentials_for_identity(
                IdentityId=identity_id,
                Logins={
                    f"cognito-idp.{self.region}.amazonaws.com/{self.user_pool_id}": id_token
                },
            )

            credentials = credentials_response["Credentials"]

            return {
                "access_key_id": credentials["AccessKeyId"],
                "secret_access_key": credentials["SecretKey"],
                "session_token": credentials["SessionToken"],
                "expiration": credentials["Expiration"].isoformat(),
                "identity_id": identity_id,
            }

        except Exception as e:
            raise Exception(f"Failed to get AWS credentials: {str(e)}")

    def validate_token(self, access_token: str) -> bool:
        """
        Validate an access token.

        Args:
            access_token: Access token to validate

        Returns:
            True if token is valid, False otherwise
        """
        try:
            self.cognito_idp.get_user(AccessToken=access_token)
            return True
        except Exception:
            return False

    def get_user_info(self, access_token: str) -> Dict[str, any]:
        """
        Get user information from access token.

        Args:
            access_token: Valid access token

        Returns:
            Dictionary containing user attributes

        Raises:
            Exception: If token is invalid or user info retrieval fails
        """
        try:
            response = self.cognito_idp.get_user(AccessToken=access_token)

            user_attributes = {}
            for attr in response["UserAttributes"]:
                user_attributes[attr["Name"]] = attr["Value"]

            return {
                "username": response["Username"],
                "attributes": user_attributes,
            }

        except Exception as e:
            raise Exception(f"Failed to get user info: {str(e)}")

    def change_password(
        self, access_token: str, old_password: str, new_password: str
    ) -> bool:
        """
        Change user password.

        Args:
            access_token: Valid access token
            old_password: Current password
            new_password: New password

        Returns:
            True if password change successful

        Raises:
            Exception: If password change fails
        """
        try:
            self.cognito_idp.change_password(
                AccessToken=access_token,
                PreviousPassword=old_password,
                ProposedPassword=new_password,
            )
            return True

        except Exception as e:
            raise Exception(f"Password change failed: {str(e)}")

    def sign_out(self, access_token: str) -> bool:
        """
        Sign out user (invalidate tokens).

        Args:
            access_token: Valid access token

        Returns:
            True if sign out successful

        Raises:
            Exception: If sign out fails
        """
        try:
            self.cognito_idp.global_sign_out(AccessToken=access_token)
            return True

        except Exception as e:
            raise Exception(f"Sign out failed: {str(e)}")


class SessionManager:
    """Manages authentication sessions with automatic token refresh."""

    def __init__(self, authenticator: CognitoAuthenticator):
        """
        Initialize session manager.

        Args:
            authenticator: CognitoAuthenticator instance
        """
        self.authenticator = authenticator
        self.session_data: Optional[Dict[str, any]] = None
        self.aws_credentials: Optional[Dict[str, str]] = None

    def login(self, username: str, password: str) -> Dict[str, any]:
        """
        Login and create session.

        Args:
            username: User's username
            password: User's password

        Returns:
            Dictionary containing session information
        """
        # Authenticate user
        auth_data = self.authenticator.authenticate(username, password)
        self.session_data = auth_data

        # Get AWS credentials
        self.aws_credentials = self.authenticator.get_aws_credentials(
            auth_data["id_token"]
        )

        return {
            "authenticated": True,
            "username": username,
            "expires_at": auth_data["expires_at"],
            "aws_credentials": self.aws_credentials,
        }

    def refresh_session(self) -> bool:
        """
        Refresh session tokens if needed.

        Returns:
            True if refresh successful
        """
        if not self.session_data or "refresh_token" not in self.session_data:
            return False

        try:
            # Refresh tokens
            new_tokens = self.authenticator.refresh_tokens(
                self.session_data["refresh_token"]
            )

            # Update session data
            self.session_data.update(new_tokens)

            # Get new AWS credentials
            self.aws_credentials = self.authenticator.get_aws_credentials(
                new_tokens["id_token"]
            )

            return True

        except Exception:
            return False

    def is_session_valid(self) -> bool:
        """
        Check if current session is valid.

        Returns:
            True if session is valid
        """
        if not self.session_data:
            return False

        # Check if token has expired
        expires_at = datetime.fromisoformat(self.session_data["expires_at"])
        # Make datetime.now() timezone-aware if expires_at is timezone-aware
        now = datetime.now(expires_at.tzinfo) if expires_at.tzinfo else datetime.now()
        if now >= expires_at:
            # Try to refresh
            return self.refresh_session()

        return True

    def get_aws_credentials(self) -> Optional[Dict[str, str]]:
        """
        Get current AWS credentials, refreshing if needed.

        Returns:
            Dictionary containing AWS credentials or None if session invalid
        """
        if not self.is_session_valid():
            return None

        # Check if AWS credentials need refresh
        if self.aws_credentials:
            expiration = datetime.fromisoformat(self.aws_credentials["expiration"])
            # Make datetime.now() timezone-aware if expiration is timezone-aware
            now = datetime.now(expiration.tzinfo) if expiration.tzinfo else datetime.now()
            if now >= expiration:
                # Refresh AWS credentials
                self.aws_credentials = self.authenticator.get_aws_credentials(
                    self.session_data["id_token"]
                )

        return self.aws_credentials

    def logout(self) -> bool:
        """
        Logout and clear session.

        Returns:
            True if logout successful
        """
        if self.session_data and "access_token" in self.session_data:
            try:
                self.authenticator.sign_out(self.session_data["access_token"])
            except Exception:
                pass  # Continue with local cleanup even if server sign out fails

        self.session_data = None
        self.aws_credentials = None
        return True


def create_authenticator_from_env() -> CognitoAuthenticator:
    """
    Create CognitoAuthenticator from environment variables.

    Environment variables required:
    - COGNITO_USER_POOL_ID
    - COGNITO_CLIENT_ID
    - COGNITO_IDENTITY_POOL_ID
    - AWS_REGION (optional, defaults to us-east-1)

    Returns:
        CognitoAuthenticator instance

    Raises:
        ValueError: If required environment variables are missing
    """
    user_pool_id = os.getenv("COGNITO_USER_POOL_ID")
    client_id = os.getenv("COGNITO_CLIENT_ID")
    identity_pool_id = os.getenv("COGNITO_IDENTITY_POOL_ID")
    region = os.getenv("AWS_REGION", "us-east-1")

    if not all([user_pool_id, client_id, identity_pool_id]):
        raise ValueError(
            "Missing required environment variables: "
            "COGNITO_USER_POOL_ID, COGNITO_CLIENT_ID, COGNITO_IDENTITY_POOL_ID"
        )

    return CognitoAuthenticator(
        user_pool_id=user_pool_id,
        client_id=client_id,
        identity_pool_id=identity_pool_id,
        region=region,
    )
