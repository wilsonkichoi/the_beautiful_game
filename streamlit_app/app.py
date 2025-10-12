"""
Soccer Analytics AI - Streamlit Chat Application

A mobile-responsive web chat interface for soccer analytics powered by AWS AgentCore Runtime.
Features Cognito authentication, real-time chat, and structured analytics display.

Requirements:
- COGNITO_USER_POOL_ID: Cognito User Pool ID
- COGNITO_CLIENT_ID: Cognito User Pool Client ID
- COGNITO_IDENTITY_POOL_ID: Cognito Identity Pool ID
- AGENT_RUNTIME_ARN: AgentCore Runtime ARN
- AWS_REGION: AWS region (default: us-east-1)

Usage:
    uv run streamlit run app.py
"""

import streamlit as st
import boto3
import json
import uuid
from pathlib import Path
import sys

# Add parent directory to path for imports
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from src.cognito_auth import CognitoAuthenticator, SessionManager  # noqa: E402
from streamlit_app.config_loader import load_config  # noqa: E402


class StreamlitChatApp:
    """Main Streamlit chat application for soccer analytics."""

    def __init__(self):
        """Initialize the chat application."""
        self.setup_page_config()
        # self.load_custom_css()
        self.initialize_session_state()
        self.load_environment_config()

    def setup_page_config(self):
        """Configure Streamlit page settings for mobile-responsive design."""
        st.set_page_config(
            page_title="Soccer Analytics AI",
            page_icon="⚽",
            layout="centered",
            menu_items=None,  # Remove all menu items for security
        )

    def load_custom_css(self):
        """Load custom CSS for mobile-responsive design."""
        st.markdown(
            """
            <style>
            /* SECURITY: Hide all Streamlit branding and menu items */
            #MainMenu {visibility: hidden;}
            footer {visibility: hidden;}
            .stDeployButton {display: none !important;}
            button[kind="header"] {display: none !important;}
            [data-testid="stHeader"] button {display: none !important;}
            
            /* Hide the Streamlit header */
            section[data-testid="stHeader"] {
                display: none !important;
            }
            
            /* Remove the toolbar */
            .stToolbar {
                display: none !important;
            }
            
            /* Remove the white decoration bar at top */
            div[data-testid="stDecoration"] {
                display: none !important;
            }
            
            div[data-testid="stStatusWidget"] {
                display: none !important;
            }
            
            /* Reduce top padding and ensure content is above hidden elements */
            .block-container {
                padding-top: 2rem;
                position: relative;
                z-index: 1;
            }
            
            /* Ensure main content area is properly positioned */
            .main {
                position: relative;
                z-index: 1;
            }
            
            /* Push hidden header behind content */
            section[data-testid="stHeader"] {
                z-index: -1 !important;
            }
            
            /* Mobile-first responsive design */
            .main {
                padding: 1rem;
            }
            
            /* Chat message styling */
            .stChatMessage {
                padding: 1rem;
                border-radius: 0.5rem;
                margin-bottom: 1rem;
            }
            
            /* Input field styling */
            .stChatInputContainer {
                padding: 1rem 0;
            }
            
            /* Button styling */
            .stButton button {
                width: 100%;
                border-radius: 0.5rem;
                padding: 0.75rem;
                font-weight: 600;
            }
            
            /* Login form styling */
            .login-container {
                max-width: 400px;
                margin: 2rem auto;
                padding: 2rem;
                border-radius: 1rem;
                background-color: #f8f9fa;
            }
            
            /* Mobile responsiveness */
            @media (max-width: 768px) {
                .main {
                    padding: 0.5rem;
                }
                .login-container {
                    margin: 1rem auto;
                    padding: 1rem;
                }
            }
            
            /* Loading indicator */
            .stSpinner {
                text-align: center;
            }
            
            /* Error message styling */
            .stAlert {
                border-radius: 0.5rem;
                margin: 1rem 0;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

    def initialize_session_state(self):
        """Initialize Streamlit session state variables."""
        if "authenticated" not in st.session_state:
            st.session_state.authenticated = False

        if "messages" not in st.session_state:
            st.session_state.messages = []

        if "session_manager" not in st.session_state:
            st.session_state.session_manager = None

        if "username" not in st.session_state:
            st.session_state.username = None

        if "error_message" not in st.session_state:
            st.session_state.error_message = None

        if "last_rate_limit" not in st.session_state:
            st.session_state.last_rate_limit = None

    def load_environment_config(self):
        """Load and validate configuration from multiple sources."""
        try:
            # Load configuration from multiple sources
            config = load_config()

            self.user_pool_id = config["cognito_user_pool_id"]
            self.client_id = config["cognito_client_id"]
            self.identity_pool_id = config["cognito_identity_pool_id"]
            self.agent_runtime_arn = config["agent_runtime_arn"]
            self.region = config["aws_region"]

            # Configuration loaded successfully - no display for security

        except ValueError as e:
            st.error(f"⚠️ Configuration Error\n\n{str(e)}")
            st.info(
                "💡 **Quick Setup:**\n\n"
                "1. Deploy infrastructure:\n"
                "   ```\n"
                "   cdk deploy --all --outputs-file cdk-outputs.json\n"
                "   ```\n\n"
                "2. Deploy AgentCore:\n"
                "   ```\n"
                "   uv run python agentcore/deploy_agent.py\n"
                "   ```\n\n"
                "3. Or set environment variables in `.env` file"
            )
            st.stop()

    def authenticate_user(self):
        """Display login form and handle authentication."""
        st.markdown('<div class="login-container">', unsafe_allow_html=True)

        st.title("⚽ Soccer Analytics AI")
        st.subheader("Login to continue")

        # Display error message if present
        if st.session_state.error_message:
            st.error(st.session_state.error_message)
            st.session_state.error_message = None

        with st.form("login_form", clear_on_submit=False):
            username = st.text_input(
                "Username",
                placeholder="Enter your username",
                key="login_username",
            )
            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
                key="login_password",
            )

            submit = st.form_submit_button("Login", use_container_width=True)

            if submit:
                if not username or not password:
                    st.error("Please enter both username and password")
                else:
                    with st.spinner("Authenticating..."):
                        try:
                            # Create authenticator
                            authenticator = CognitoAuthenticator(
                                user_pool_id=self.user_pool_id,
                                client_id=self.client_id,
                                identity_pool_id=self.identity_pool_id,
                                region=self.region,
                            )

                            # Create session manager
                            session_manager = SessionManager(authenticator)

                            # Attempt login
                            session_manager.login(username, password)

                            # Store in session state
                            st.session_state.authenticated = True
                            st.session_state.session_manager = session_manager
                            st.session_state.username = username

                            st.success("✅ Login successful!")
                            st.rerun()

                        except Exception as e:
                            error_msg = str(e)
                            st.error(f"❌ Authentication failed: {error_msg}")

                            # Show user-friendly error messages only
                            if (
                                "User does not exist" in error_msg
                                or "UserNotFoundException" in error_msg
                            ):
                                st.info(
                                    "💡 **User not found.** Please contact your administrator to create an account."
                                )
                            elif (
                                "Incorrect username or password" in error_msg
                                or "NotAuthorizedException" in error_msg
                            ):
                                st.info(
                                    "💡 **Incorrect credentials.** Please check your username and password."
                                )

        st.markdown("</div>", unsafe_allow_html=True)

    def chat_interface(self):
        """Display main chat interface with message history."""
        # Header with logout button
        col1, col2 = st.columns([4, 1])
        with col1:
            st.title("⚽ Soccer Analytics AI")
        with col2:
            if st.button("Logout", use_container_width=True):
                self.handle_logout()

        # Display username only
        st.caption(f"Logged in as: {st.session_state.username}")

        # Display chat messages
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # Chat input with helpful placeholder
        if prompt := st.chat_input(
            "Ask about soccer analytics... (e.g., 'predict next LBFC game')"
        ):
            # Add user message to chat
            st.session_state.messages.append({"role": "user", "content": prompt})

            # Display user message
            with st.chat_message("user"):
                st.markdown(prompt)

            # Get AI response
            with st.chat_message("assistant"):
                with st.spinner("🔍 Analyzing game data..."):
                    try:
                        response = self.get_ai_response(prompt)
                        # Add response to session state BEFORE displaying
                        st.session_state.messages.append(
                            {"role": "assistant", "content": response}
                        )
                        # Now display it
                        st.markdown(response)

                        # Show helpful tip after first query
                        if len(st.session_state.messages) == 2:
                            st.info(
                                "💡 **Tip**: You can ask about team performance, "
                                "upcoming matches, or request game predictions!"
                            )
                    except Exception as e:
                        error_msg = f"❌ Sorry, I encountered an error: {str(e)}"
                        st.error(error_msg)
                        st.session_state.messages.append(
                            {"role": "assistant", "content": error_msg}
                        )

                        # Show helpful recovery message
                        st.info(
                            "💡 **Troubleshooting**: If the error persists, try:\n"
                            "- Refreshing the page\n"
                            "- Logging out and back in\n"
                            "- Simplifying your query"
                        )

    def format_soccer_response(self, response: str) -> str:
        """
        Format soccer analytics response for better display.

        Args:
            response: Raw response from agent

        Returns:
            Formatted response (preserves original formatting)
        """
        # Just return the response as-is to preserve LLM formatting
        return response

    def handle_logout(self):
        """Handle user logout."""
        try:
            if st.session_state.session_manager:
                st.session_state.session_manager.logout()
        except Exception:
            pass  # Continue with logout even if server sign out fails

        # Clear session state
        st.session_state.authenticated = False
        st.session_state.session_manager = None
        st.session_state.username = None
        st.session_state.messages = []
        st.session_state.last_rate_limit = None

        st.rerun()

    def get_ai_response(self, query: str) -> str:
        """
        Get AI response from AgentCore Runtime.

        Args:
            query: User's query

        Returns:
            AI-generated response

        Raises:
            Exception: If request fails
        """

        try:
            # Check session validity and refresh if needed
            if not st.session_state.session_manager.is_session_valid():
                raise Exception("Session expired. Please login again.")

            # Get AWS credentials
            aws_credentials = st.session_state.session_manager.get_aws_credentials()
            if not aws_credentials:
                raise Exception("Failed to get AWS credentials. Please login again.")

            # Minimal logging for production (no sensitive data)
            print(f"[INFO] Processing query from user: {st.session_state.username}")

            # Create Bedrock AgentCore client with temporary credentials and increased timeout
            from botocore.config import Config as BotoConfig

            boto_config = BotoConfig(
                read_timeout=300,  # 5 minutes for LLM responses
                connect_timeout=60,  # 1 minute for connection
                retries={"max_attempts": 0},  # Don't retry on timeout
            )

            client = boto3.client(
                "bedrock-agentcore",
                region_name=self.region,
                aws_access_key_id=aws_credentials["access_key_id"],
                aws_secret_access_key=aws_credentials["secret_access_key"],
                aws_session_token=aws_credentials["session_token"],
                config=boto_config,
            )

            # Generate session ID (min 33 characters required)
            session_id = f"streamlit-{st.session_state.username}-{uuid.uuid4()}"

            # Prepare payload as JSON (agent expects 'prompt' field)
            payload_data = {"prompt": query, "sessionId": session_id}
            payload_bytes = json.dumps(payload_data).encode("utf-8")

            # Invoke agent runtime with correct parameters
            response = client.invoke_agent_runtime(
                agentRuntimeArn=self.agent_runtime_arn,
                contentType="application/json",
                accept="application/json",
                runtimeSessionId=session_id,
                payload=payload_bytes,
            )

            # Read streaming response
            if "response" in response:
                stream = response["response"]
                body_bytes = stream.read()
                body_text = body_bytes.decode("utf-8")

                # Try to parse as JSON, otherwise return as text
                try:
                    result = json.loads(body_text)

                    # Extract the actual response text if it's in a structured format
                    if isinstance(result, dict):
                        # Check for rate limit error from AgentCore
                        if result.get("error") == "rate_limit_exceeded":
                            retry_after = result.get("retry_after", 60)
                            # Convert Decimal to int if needed
                            if hasattr(retry_after, "__int__"):
                                retry_after = int(retry_after)

                            message = result.get("message", "Rate limit exceeded")
                            remaining = result.get("remaining", 0)
                            limit = result.get("limit", 10)

                            # Store rate limit info for display
                            st.session_state.last_rate_limit = {
                                "remaining": remaining,
                                "total": limit,
                            }

                            return (
                                f"⏱️ **Rate Limit Exceeded**\n\n"
                                f"{message}\n\n"
                                f"💡 **Tip**: Rate limits help ensure fair usage for all users. "
                                f"Please wait a moment before trying again."
                            )

                        # Store rate limit info from successful response
                        if "rate_limit_remaining" in result:
                            st.session_state.last_rate_limit = {
                                "remaining": result.get("rate_limit_remaining", 0),
                                "total": result.get("rate_limit_total", 10),
                            }

                        # Try different possible keys for the response
                        response_text = (
                            result.get("result")  # AgentCore returns 'result'
                            or result.get("response")
                            or result.get("output")
                            or result.get("text")
                            or body_text
                        )

                        # Format the response for better display
                        return self.format_soccer_response(response_text)
                    return self.format_soccer_response(body_text)
                except json.JSONDecodeError:
                    # Check if it's a string representation of a rate limit error dict
                    if (
                        "rate_limit_exceeded" in body_text
                        and "retry_after" in body_text
                    ):
                        # Try to extract the message using string parsing as fallback
                        import re

                        message_match = re.search(r"'message':\s*'([^']+)'", body_text)
                        retry_match = re.search(
                            r"'retry_after':\s*Decimal\('(\d+)'\)", body_text
                        )

                        if message_match:
                            message = message_match.group(1)
                            retry_after = retry_match.group(1) if retry_match else "60"

                            # Store rate limit info
                            st.session_state.last_rate_limit = {
                                "remaining": 0,
                                "total": 10,
                            }

                            return (
                                f"⏱️ **Rate Limit Exceeded**\n\n"
                                f"{message}\n\n"
                                f"💡 **Tip**: Rate limits help ensure fair usage for all users. "
                                f"Please wait a moment before trying again."
                            )

                    return self.format_soccer_response(body_text)
            else:
                return "No response from agent."
        except Exception as e:
            # Minimal error logging (no sensitive data)
            print(f"[ERROR] Query processing failed: {type(e).__name__}")

            # Handle session expiration
            error_str = str(e)
            if "expired" in error_str.lower() or "credentials" in error_str.lower():
                st.session_state.error_message = (
                    "Your session has expired. Please login again."
                )
                st.session_state.authenticated = False
                st.rerun()

            # Re-raise with more context
            raise Exception(f"Failed to get AI response: {str(e)}")

    def run(self):
        """Main application entry point."""
        if not st.session_state.authenticated:
            self.authenticate_user()
        else:
            self.chat_interface()


def main():
    """Application entry point."""
    app = StreamlitChatApp()
    app.run()


if __name__ == "__main__":
    main()
