"""
Unit tests for Cognito authentication system.

Requirements: 8.9, 8.10
"""

from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from src.cognito_auth import CognitoAuthenticator, SessionManager


class TestCognitoAuthenticator:
    """Test suite for CognitoAuthenticator class."""

    @pytest.fixture
    def mock_cognito_clients(self):
        """Mock Cognito clients for testing."""
        with patch("src.cognito_auth.boto3") as mock_boto3:
            mock_idp = MagicMock()
            mock_identity = MagicMock()
            
            # Set up exception classes
            class NotAuthorizedException(Exception):
                pass
            
            class UserNotFoundException(Exception):
                pass
            
            # Configure exceptions attribute
            mock_idp.exceptions = MagicMock()
            mock_idp.exceptions.NotAuthorizedException = NotAuthorizedException
            mock_idp.exceptions.UserNotFoundException = UserNotFoundException
            
            def client_factory(service_name, **kwargs):
                if service_name == "cognito-idp":
                    return mock_idp
                elif service_name == "cognito-identity":
                    return mock_identity
                return MagicMock()
            
            mock_boto3.client.side_effect = client_factory
            
            yield {
                "idp": mock_idp,
                "identity": mock_identity,
                "boto3": mock_boto3
            }

    @pytest.fixture
    def authenticator(self, mock_cognito_clients):
        """Create authenticator with mocked clients."""
        auth = CognitoAuthenticator(
            user_pool_id="us-east-1_TEST123",
            client_id="test-client-id",
            identity_pool_id="us-east-1:test-identity-pool",
            region="us-east-1"
        )
        return auth

    def test_authenticate_success(self, authenticator, mock_cognito_clients):
        """Test successful authentication."""
        # Mock successful authentication response
        mock_cognito_clients["idp"].initiate_auth.return_value = {
            "AuthenticationResult": {
                "IdToken": "test-id-token",
                "AccessToken": "test-access-token",
                "RefreshToken": "test-refresh-token",
                "ExpiresIn": 3600
            }
        }
        
        result = authenticator.authenticate("testuser", "testpass")
        
        assert result["id_token"] == "test-id-token"
        assert result["access_token"] == "test-access-token"
        assert result["refresh_token"] == "test-refresh-token"
        assert result["username"] == "testuser"
        assert "expires_at" in result
        
        # Verify correct API call
        mock_cognito_clients["idp"].initiate_auth.assert_called_once_with(
            ClientId="test-client-id",
            AuthFlow="USER_PASSWORD_AUTH",
            AuthParameters={"USERNAME": "testuser", "PASSWORD": "testpass"}
        )

    def test_authenticate_invalid_credentials(self, authenticator, mock_cognito_clients):
        """Test authentication with invalid credentials."""
        # Mock authentication failure
        NotAuthorizedException = mock_cognito_clients["idp"].exceptions.NotAuthorizedException
        mock_cognito_clients["idp"].initiate_auth.side_effect = NotAuthorizedException("Incorrect username or password")
        
        with pytest.raises(Exception) as exc_info:
            authenticator.authenticate("testuser", "wrongpass")
        
        assert "Invalid username or password" in str(exc_info.value)

    def test_authenticate_user_not_found(self, authenticator, mock_cognito_clients):
        """Test authentication with non-existent user."""
        # Mock user not found
        UserNotFoundException = mock_cognito_clients["idp"].exceptions.UserNotFoundException
        mock_cognito_clients["idp"].initiate_auth.side_effect = UserNotFoundException("User does not exist")
        
        with pytest.raises(Exception) as exc_info:
            authenticator.authenticate("nonexistent", "testpass")
        
        assert "User not found" in str(exc_info.value)

    def test_refresh_tokens_success(self, authenticator, mock_cognito_clients):
        """Test successful token refresh."""
        # Mock successful token refresh
        mock_cognito_clients["idp"].initiate_auth.return_value = {
            "AuthenticationResult": {
                "IdToken": "new-id-token",
                "AccessToken": "new-access-token",
                "ExpiresIn": 3600
            }
        }
        
        result = authenticator.refresh_tokens("test-refresh-token")
        
        assert result["id_token"] == "new-id-token"
        assert result["access_token"] == "new-access-token"
        assert "expires_at" in result
        
        # Verify correct API call
        mock_cognito_clients["idp"].initiate_auth.assert_called_once_with(
            ClientId="test-client-id",
            AuthFlow="REFRESH_TOKEN_AUTH",
            AuthParameters={"REFRESH_TOKEN": "test-refresh-token"}
        )

    def test_refresh_tokens_failure(self, authenticator, mock_cognito_clients):
        """Test token refresh failure."""
        # Mock refresh failure
        mock_cognito_clients["idp"].initiate_auth.side_effect = Exception("Invalid refresh token")
        
        with pytest.raises(Exception) as exc_info:
            authenticator.refresh_tokens("invalid-token")
        
        assert "Token refresh failed" in str(exc_info.value)

    def test_get_aws_credentials_success(self, authenticator, mock_cognito_clients):
        """Test successful AWS credential exchange."""
        # Mock get_id response
        mock_cognito_clients["identity"].get_id.return_value = {
            "IdentityId": "us-east-1:test-identity-id"
        }
        
        # Mock get_credentials_for_identity response
        expiration = datetime.now() + timedelta(hours=1)
        mock_cognito_clients["identity"].get_credentials_for_identity.return_value = {
            "Credentials": {
                "AccessKeyId": "ASIA-TEST-KEY",
                "SecretKey": "test-secret-key",
                "SessionToken": "test-session-token",
                "Expiration": expiration
            }
        }
        
        result = authenticator.get_aws_credentials("test-id-token")
        
        assert result["access_key_id"] == "ASIA-TEST-KEY"
        assert result["secret_access_key"] == "test-secret-key"
        assert result["session_token"] == "test-session-token"
        assert result["identity_id"] == "us-east-1:test-identity-id"
        assert "expiration" in result
        
        # Verify correct API calls
        mock_cognito_clients["identity"].get_id.assert_called_once()
        mock_cognito_clients["identity"].get_credentials_for_identity.assert_called_once()

    def test_get_aws_credentials_failure(self, authenticator, mock_cognito_clients):
        """Test AWS credential exchange failure."""
        # Mock credential exchange failure
        mock_cognito_clients["identity"].get_id.side_effect = Exception("Invalid token")
        
        with pytest.raises(Exception) as exc_info:
            authenticator.get_aws_credentials("invalid-token")
        
        assert "Failed to get AWS credentials" in str(exc_info.value)

    def test_validate_token_valid(self, authenticator, mock_cognito_clients):
        """Test validation of valid token."""
        # Mock successful get_user response
        mock_cognito_clients["idp"].get_user.return_value = {
            "Username": "testuser",
            "UserAttributes": []
        }
        
        is_valid = authenticator.validate_token("valid-token")
        
        assert is_valid is True
        mock_cognito_clients["idp"].get_user.assert_called_once_with(AccessToken="valid-token")

    def test_validate_token_invalid(self, authenticator, mock_cognito_clients):
        """Test validation of invalid token."""
        # Mock get_user failure
        mock_cognito_clients["idp"].get_user.side_effect = Exception("Invalid token")
        
        is_valid = authenticator.validate_token("invalid-token")
        
        assert is_valid is False

    def test_get_user_info_success(self, authenticator, mock_cognito_clients):
        """Test getting user information."""
        # Mock get_user response
        mock_cognito_clients["idp"].get_user.return_value = {
            "Username": "testuser",
            "UserAttributes": [
                {"Name": "email", "Value": "test@example.com"},
                {"Name": "sub", "Value": "test-user-id"}
            ]
        }
        
        result = authenticator.get_user_info("test-token")
        
        assert result["username"] == "testuser"
        assert result["attributes"]["email"] == "test@example.com"
        assert result["attributes"]["sub"] == "test-user-id"

    def test_get_user_info_failure(self, authenticator, mock_cognito_clients):
        """Test get user info failure."""
        # Mock get_user failure
        mock_cognito_clients["idp"].get_user.side_effect = Exception("Invalid token")
        
        with pytest.raises(Exception) as exc_info:
            authenticator.get_user_info("invalid-token")
        
        assert "Failed to get user info" in str(exc_info.value)

    def test_change_password_success(self, authenticator, mock_cognito_clients):
        """Test successful password change."""
        # Mock successful password change
        mock_cognito_clients["idp"].change_password.return_value = {}
        
        result = authenticator.change_password("test-token", "oldpass", "newpass")
        
        assert result is True
        mock_cognito_clients["idp"].change_password.assert_called_once_with(
            AccessToken="test-token",
            PreviousPassword="oldpass",
            ProposedPassword="newpass"
        )

    def test_change_password_failure(self, authenticator, mock_cognito_clients):
        """Test password change failure."""
        # Mock password change failure
        mock_cognito_clients["idp"].change_password.side_effect = Exception("Invalid password")
        
        with pytest.raises(Exception) as exc_info:
            authenticator.change_password("test-token", "oldpass", "newpass")
        
        assert "Password change failed" in str(exc_info.value)

    def test_sign_out_success(self, authenticator, mock_cognito_clients):
        """Test successful sign out."""
        # Mock successful sign out
        mock_cognito_clients["idp"].global_sign_out.return_value = {}
        
        result = authenticator.sign_out("test-token")
        
        assert result is True
        mock_cognito_clients["idp"].global_sign_out.assert_called_once_with(AccessToken="test-token")

    def test_sign_out_failure(self, authenticator, mock_cognito_clients):
        """Test sign out failure."""
        # Mock sign out failure
        mock_cognito_clients["idp"].global_sign_out.side_effect = Exception("Sign out failed")
        
        with pytest.raises(Exception) as exc_info:
            authenticator.sign_out("test-token")
        
        assert "Sign out failed" in str(exc_info.value)


class TestSessionManager:
    """Test suite for SessionManager class."""

    @pytest.fixture
    def mock_authenticator(self):
        """Create mock authenticator."""
        auth = MagicMock(spec=CognitoAuthenticator)
        return auth

    @pytest.fixture
    def session_manager(self, mock_authenticator):
        """Create session manager with mock authenticator."""
        return SessionManager(mock_authenticator)

    def test_login_success(self, session_manager, mock_authenticator):
        """Test successful login."""
        # Mock authentication response
        expires_at = (datetime.now() + timedelta(hours=1)).isoformat()
        mock_authenticator.authenticate.return_value = {
            "id_token": "test-id-token",
            "access_token": "test-access-token",
            "refresh_token": "test-refresh-token",
            "expires_at": expires_at,
            "username": "testuser"
        }
        
        # Mock AWS credentials
        mock_authenticator.get_aws_credentials.return_value = {
            "access_key_id": "ASIA-TEST",
            "secret_access_key": "test-secret",
            "session_token": "test-token",
            "identity_id": "test-id",
            "expiration": expires_at
        }
        
        result = session_manager.login("testuser", "testpass")
        
        assert result["authenticated"] is True
        assert result["username"] == "testuser"
        assert "aws_credentials" in result
        assert session_manager.session_data is not None
        assert session_manager.aws_credentials is not None

    def test_is_session_valid_with_valid_session(self, session_manager):
        """Test session validity check with valid session."""
        # Set up valid session
        expires_at = (datetime.now() + timedelta(hours=1)).isoformat()
        session_manager.session_data = {
            "expires_at": expires_at,
            "access_token": "test-token"
        }
        
        is_valid = session_manager.is_session_valid()
        
        assert is_valid is True

    def test_is_session_valid_with_expired_session(self, session_manager, mock_authenticator):
        """Test session validity check with expired session."""
        # Set up expired session
        expires_at = (datetime.now() - timedelta(hours=1)).isoformat()
        session_manager.session_data = {
            "expires_at": expires_at,
            "refresh_token": "test-refresh-token"
        }
        
        # Mock successful refresh
        new_expires_at = (datetime.now() + timedelta(hours=1)).isoformat()
        mock_authenticator.refresh_tokens.return_value = {
            "id_token": "new-id-token",
            "access_token": "new-access-token",
            "expires_at": new_expires_at
        }
        
        mock_authenticator.get_aws_credentials.return_value = {
            "access_key_id": "ASIA-NEW",
            "secret_access_key": "new-secret",
            "session_token": "new-token",
            "identity_id": "test-id",
            "expiration": new_expires_at
        }
        
        is_valid = session_manager.is_session_valid()
        
        assert is_valid is True
        mock_authenticator.refresh_tokens.assert_called_once()

    def test_is_session_valid_with_no_session(self, session_manager):
        """Test session validity check with no session."""
        session_manager.session_data = None
        
        is_valid = session_manager.is_session_valid()
        
        assert is_valid is False

    def test_refresh_session_success(self, session_manager, mock_authenticator):
        """Test successful session refresh."""
        # Set up session with refresh token
        session_manager.session_data = {
            "refresh_token": "test-refresh-token",
            "expires_at": (datetime.now() - timedelta(hours=1)).isoformat()
        }
        
        # Mock successful refresh
        new_expires_at = (datetime.now() + timedelta(hours=1)).isoformat()
        mock_authenticator.refresh_tokens.return_value = {
            "id_token": "new-id-token",
            "access_token": "new-access-token",
            "expires_at": new_expires_at
        }
        
        mock_authenticator.get_aws_credentials.return_value = {
            "access_key_id": "ASIA-NEW",
            "secret_access_key": "new-secret",
            "session_token": "new-token",
            "identity_id": "test-id",
            "expiration": new_expires_at
        }
        
        result = session_manager.refresh_session()
        
        assert result is True
        assert session_manager.session_data["id_token"] == "new-id-token"
        assert session_manager.aws_credentials["access_key_id"] == "ASIA-NEW"

    def test_refresh_session_failure(self, session_manager, mock_authenticator):
        """Test session refresh failure."""
        # Set up session with refresh token
        session_manager.session_data = {
            "refresh_token": "test-refresh-token"
        }
        
        # Mock refresh failure
        mock_authenticator.refresh_tokens.side_effect = Exception("Refresh failed")
        
        result = session_manager.refresh_session()
        
        assert result is False

    def test_get_aws_credentials_with_valid_session(self, session_manager):
        """Test getting AWS credentials with valid session."""
        # Set up valid session
        expires_at = (datetime.now() + timedelta(hours=1)).isoformat()
        session_manager.session_data = {
            "expires_at": expires_at,
            "id_token": "test-id-token"
        }
        session_manager.aws_credentials = {
            "access_key_id": "ASIA-TEST",
            "expiration": expires_at
        }
        
        credentials = session_manager.get_aws_credentials()
        
        assert credentials is not None
        assert credentials["access_key_id"] == "ASIA-TEST"

    def test_get_aws_credentials_with_expired_credentials(self, session_manager, mock_authenticator):
        """Test getting AWS credentials when they're expired."""
        # Set up session with expired credentials
        session_expires = (datetime.now() + timedelta(hours=1)).isoformat()
        creds_expired = (datetime.now() - timedelta(minutes=5)).isoformat()
        
        session_manager.session_data = {
            "expires_at": session_expires,
            "id_token": "test-id-token"
        }
        session_manager.aws_credentials = {
            "access_key_id": "ASIA-OLD",
            "expiration": creds_expired
        }
        
        # Mock new credentials
        new_expiration = (datetime.now() + timedelta(hours=1)).isoformat()
        mock_authenticator.get_aws_credentials.return_value = {
            "access_key_id": "ASIA-NEW",
            "secret_access_key": "new-secret",
            "session_token": "new-token",
            "identity_id": "test-id",
            "expiration": new_expiration
        }
        
        credentials = session_manager.get_aws_credentials()
        
        assert credentials is not None
        assert credentials["access_key_id"] == "ASIA-NEW"
        mock_authenticator.get_aws_credentials.assert_called_once()

    def test_get_aws_credentials_with_invalid_session(self, session_manager):
        """Test getting AWS credentials with invalid session."""
        session_manager.session_data = None
        
        credentials = session_manager.get_aws_credentials()
        
        assert credentials is None

    def test_logout_success(self, session_manager, mock_authenticator):
        """Test successful logout."""
        # Set up session
        session_manager.session_data = {
            "access_token": "test-token"
        }
        session_manager.aws_credentials = {
            "access_key_id": "ASIA-TEST"
        }
        
        # Mock successful sign out
        mock_authenticator.sign_out.return_value = True
        
        result = session_manager.logout()
        
        assert result is True
        assert session_manager.session_data is None
        assert session_manager.aws_credentials is None
        mock_authenticator.sign_out.assert_called_once_with("test-token")

    def test_logout_with_sign_out_failure(self, session_manager, mock_authenticator):
        """Test logout when server sign out fails."""
        # Set up session
        session_manager.session_data = {
            "access_token": "test-token"
        }
        
        # Mock sign out failure
        mock_authenticator.sign_out.side_effect = Exception("Sign out failed")
        
        result = session_manager.logout()
        
        # Should still succeed locally
        assert result is True
        assert session_manager.session_data is None

    def test_logout_with_no_session(self, session_manager):
        """Test logout with no active session."""
        session_manager.session_data = None
        
        result = session_manager.logout()
        
        assert result is True


class TestCognitoAuthIntegration:
    """Integration tests for Cognito authentication flow."""

    @pytest.fixture
    def mock_cognito_clients(self):
        """Mock Cognito clients for integration testing."""
        with patch("src.cognito_auth.boto3") as mock_boto3:
            mock_idp = MagicMock()
            mock_identity = MagicMock()
            
            def client_factory(service_name, **kwargs):
                if service_name == "cognito-idp":
                    return mock_idp
                elif service_name == "cognito-identity":
                    return mock_identity
                return MagicMock()
            
            mock_boto3.client.side_effect = client_factory
            
            yield {
                "idp": mock_idp,
                "identity": mock_identity
            }

    def test_complete_authentication_flow(self, mock_cognito_clients):
        """Test complete authentication flow from login to AWS credentials."""
        # Create authenticator
        auth = CognitoAuthenticator(
            user_pool_id="us-east-1_TEST123",
            client_id="test-client-id",
            identity_pool_id="us-east-1:test-identity-pool"
        )
        
        # Mock authentication
        expires_at = datetime.now() + timedelta(hours=1)
        mock_cognito_clients["idp"].initiate_auth.return_value = {
            "AuthenticationResult": {
                "IdToken": "test-id-token",
                "AccessToken": "test-access-token",
                "RefreshToken": "test-refresh-token",
                "ExpiresIn": 3600
            }
        }
        
        # Mock get_id
        mock_cognito_clients["identity"].get_id.return_value = {
            "IdentityId": "us-east-1:test-identity-id"
        }
        
        # Mock get_credentials_for_identity
        mock_cognito_clients["identity"].get_credentials_for_identity.return_value = {
            "Credentials": {
                "AccessKeyId": "ASIA-TEST-KEY",
                "SecretKey": "test-secret-key",
                "SessionToken": "test-session-token",
                "Expiration": expires_at
            }
        }
        
        # Step 1: Authenticate
        auth_result = auth.authenticate("testuser", "testpass")
        assert auth_result["id_token"] == "test-id-token"
        
        # Step 2: Get AWS credentials
        credentials = auth.get_aws_credentials(auth_result["id_token"])
        assert credentials["access_key_id"] == "ASIA-TEST-KEY"
        assert credentials["identity_id"] == "us-east-1:test-identity-id"
        
        # Verify all API calls were made
        assert mock_cognito_clients["idp"].initiate_auth.called
        assert mock_cognito_clients["identity"].get_id.called
        assert mock_cognito_clients["identity"].get_credentials_for_identity.called

    def test_session_lifecycle(self, mock_cognito_clients):
        """Test complete session lifecycle: login, refresh, logout."""
        # Create authenticator and session manager
        auth = CognitoAuthenticator(
            user_pool_id="us-east-1_TEST123",
            client_id="test-client-id",
            identity_pool_id="us-east-1:test-identity-pool"
        )
        session = SessionManager(auth)
        
        # Mock initial authentication
        expires_at = (datetime.now() + timedelta(hours=1)).isoformat()
        mock_cognito_clients["idp"].initiate_auth.return_value = {
            "AuthenticationResult": {
                "IdToken": "test-id-token",
                "AccessToken": "test-access-token",
                "RefreshToken": "test-refresh-token",
                "ExpiresIn": 3600
            }
        }
        
        # Mock AWS credentials
        mock_cognito_clients["identity"].get_id.return_value = {
            "IdentityId": "us-east-1:test-identity-id"
        }
        mock_cognito_clients["identity"].get_credentials_for_identity.return_value = {
            "Credentials": {
                "AccessKeyId": "ASIA-TEST",
                "SecretKey": "test-secret",
                "SessionToken": "test-token",
                "Expiration": datetime.now() + timedelta(hours=1)
            }
        }
        
        # Step 1: Login
        login_result = session.login("testuser", "testpass")
        assert login_result["authenticated"] is True
        assert session.is_session_valid() is True
        
        # Step 2: Get credentials
        credentials = session.get_aws_credentials()
        assert credentials is not None
        assert credentials["access_key_id"] == "ASIA-TEST"
        
        # Step 3: Logout
        logout_result = session.logout()
        assert logout_result is True
        assert session.session_data is None
