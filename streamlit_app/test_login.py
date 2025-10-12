#!/usr/bin/env python3
"""
Simple test to verify Cognito login works.
This helps debug authentication issues.

Usage:
    # Load environment variables first
    source streamlit_app/load_env.sh
    
    # Then run this script
    uv run python streamlit_app/test_login.py testuser TestPass123!
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from src.cognito_auth import CognitoAuthenticator, SessionManager


def test_login(username: str, password: str):
    """Test Cognito login with given credentials."""
    
    print("🧪 Testing Cognito Login")
    print("=" * 70)
    
    # Get configuration from environment
    user_pool_id = os.getenv("COGNITO_USER_POOL_ID")
    client_id = os.getenv("COGNITO_CLIENT_ID")
    identity_pool_id = os.getenv("COGNITO_IDENTITY_POOL_ID")
    region = os.getenv("AWS_REGION", "us-east-1")
    
    # Verify environment variables
    print("\n📋 Configuration:")
    print(f"User Pool ID: {user_pool_id}")
    print(f"Client ID: {client_id[:10]}..." if client_id else "Client ID: NOT SET")
    print(f"Identity Pool ID: {identity_pool_id[:20]}..." if identity_pool_id else "Identity Pool ID: NOT SET")
    print(f"Region: {region}")
    print(f"Username: {username}")
    print()
    
    if not all([user_pool_id, client_id, identity_pool_id]):
        print("❌ Error: Missing environment variables!")
        print("\nRun: source streamlit_app/load_env.sh")
        return False
    
    try:
        print("🔐 Step 1: Creating authenticator...")
        authenticator = CognitoAuthenticator(
            user_pool_id=user_pool_id,
            client_id=client_id,
            identity_pool_id=identity_pool_id,
            region=region,
        )
        print("✅ Authenticator created")
        
        print("\n🔐 Step 2: Creating session manager...")
        session_manager = SessionManager(authenticator)
        print("✅ Session manager created")
        
        print(f"\n🔐 Step 3: Attempting login for user '{username}'...")
        session_info = session_manager.login(username, password)
        print("✅ Login successful!")
        
        print("\n📊 Session Information:")
        print(f"Username: {session_info['username']}")
        print(f"Authenticated: {session_info['authenticated']}")
        print(f"Expires at: {session_info['expires_at']}")
        print(f"AWS Credentials: {'✅ Present' if session_info.get('aws_credentials') else '❌ Missing'}")
        
        print("\n🔐 Step 4: Testing session validity...")
        is_valid = session_manager.is_session_valid()
        print(f"Session valid: {'✅ Yes' if is_valid else '❌ No'}")
        
        print("\n🔐 Step 5: Getting AWS credentials...")
        aws_creds = session_manager.get_aws_credentials()
        if aws_creds:
            print("✅ AWS credentials obtained")
            print(f"Access Key ID: {aws_creds['access_key_id'][:10]}...")
            print(f"Identity ID: {aws_creds['identity_id']}")
        else:
            print("❌ Failed to get AWS credentials")
        
        print("\n" + "=" * 70)
        print("✅ All tests passed!")
        print("\nYou can now login to the Streamlit app with:")
        print(f"  Username: {username}")
        print(f"  Password: {password}")
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\n🔍 Troubleshooting:")
        
        error_str = str(e)
        
        if "User does not exist" in error_str or "UserNotFoundException" in error_str:
            print("\n1. User not found in Cognito")
            print(f"   Create user with:")
            print(f"   ./scripts/create_test_user.sh {user_pool_id} {username} {password} test@example.com")
            print()
            print(f"2. Verify user exists:")
            print(f"   aws cognito-idp list-users --user-pool-id {user_pool_id}")
            
        elif "Incorrect username or password" in error_str or "NotAuthorizedException" in error_str:
            print("\n1. Check password is correct")
            print("2. Verify user is confirmed:")
            print(f"   aws cognito-idp admin-confirm-sign-up --user-pool-id {user_pool_id} --username {username}")
            
        elif "USER_PASSWORD_AUTH" in error_str:
            print("\n1. USER_PASSWORD_AUTH flow not enabled")
            print("2. Check User Pool Client configuration:")
            print(f"   aws cognito-idp describe-user-pool-client --user-pool-id {user_pool_id} --client-id {client_id}")
            
        else:
            print(f"\nUnexpected error: {error_str}")
            print("\nCheck:")
            print("1. AWS credentials are configured")
            print("2. User Pool and Client IDs are correct")
            print("3. Region is correct")
        
        import traceback
        print("\n📋 Full traceback:")
        traceback.print_exc()
        
        return False


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python test_login.py <username> <password>")
        print("\nExample:")
        print("  source streamlit_app/load_env.sh")
        print("  uv run python streamlit_app/test_login.py testuser TestPass123!")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    success = test_login(username, password)
    sys.exit(0 if success else 1)
