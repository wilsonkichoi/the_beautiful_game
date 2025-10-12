"""
Quick test to verify Streamlit app structure and imports.
This doesn't run the full app, just validates the code structure.

Run from project root:
    uv run python streamlit_app/test_streamlit_app.py

Or from streamlit_app directory:
    cd streamlit_app
    uv run python test_streamlit_app.py
"""

import sys
import os

# Add parent directory's src to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(parent_dir, "src"))


def test_imports():
    """Test that all required imports work."""
    print("Testing imports...")

    try:
        import streamlit as st  # noqa: F401

        print("✅ streamlit imported")
    except ImportError as e:
        print(f"❌ streamlit import failed: {e}")
        return False

    try:
        import boto3  # noqa: F401

        print("✅ boto3 imported")
    except ImportError as e:
        print(f"❌ boto3 import failed: {e}")
        return False

    try:
        from src.cognito_auth import CognitoAuthenticator, SessionManager  # noqa: F401

        print("✅ cognito_auth imported")
    except ImportError as e:
        print(f"❌ cognito_auth import failed: {e}")
        return False

    return True


def test_app_structure():
    """Test that the app class can be instantiated (without running Streamlit)."""
    print("\nTesting app structure...")

    # Set mock environment variables
    os.environ["COGNITO_USER_POOL_ID"] = "test-pool-id"
    os.environ["COGNITO_CLIENT_ID"] = "test-client-id"
    os.environ["COGNITO_IDENTITY_POOL_ID"] = "test-identity-pool-id"
    os.environ["AGENT_RUNTIME_ARN"] = (
        "arn:aws:bedrock:us-east-1:123456789012:agent/test-agent"
    )

    try:
        # Import the app module (this will fail if there are syntax errors)
        import app

        print("✅ app.py module loaded successfully")

        # Check that main classes exist
        assert hasattr(app, "StreamlitChatApp"), "StreamlitChatApp class not found"
        print("✅ StreamlitChatApp class exists")

        assert hasattr(app, "main"), "main function not found"
        print("✅ main function exists")

        return True

    except Exception as e:
        print(f"❌ App structure test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Streamlit App Structure Test")
    print("=" * 60)

    all_passed = True

    if not test_imports():
        all_passed = False

    if not test_app_structure():
        all_passed = False

    print("\n" + "=" * 60)
    if all_passed:
        print("✅ All tests passed!")
        print("=" * 60)
        return 0
    else:
        print("❌ Some tests failed")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
