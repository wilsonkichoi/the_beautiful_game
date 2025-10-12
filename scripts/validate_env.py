#!/usr/bin/env python3
"""
Simple environment validation script.
Checks that basic requirements are met for development.
"""
import os
import sys
from pathlib import Path

# Add src to path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import Config


def check_python_version():
    """Check Python version is 3.12+"""
    version = sys.version_info
    if version.major == 3 and version.minor >= 12:
        print(f"✅ Python version: {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print(
            f"❌ Python version: {version.major}.{version.minor}.{version.micro} (need 3.12+)"
        )
        return False


def check_environment_variables():
    """Check key environment variables"""
    config = Config()
    issues = []



    # Check at least one LLM API key
    llm_keys = [
        os.getenv("GEMINI_API_KEY"),
        os.getenv("OPENAI_API_KEY"),
        os.getenv("CLAUDE_API_KEY"),
    ]

    if any(llm_keys):
        available_llms = []
        if os.getenv("GEMINI_API_KEY"):
            available_llms.append("Gemini")
        if os.getenv("OPENAI_API_KEY"):
            available_llms.append("OpenAI")
        if os.getenv("CLAUDE_API_KEY"):
            available_llms.append("Claude")
        print(f"✅ LLM API keys: {', '.join(available_llms)}")
    else:
        issues.append(
            "No LLM API keys found (need at least one: GEMINI_API_KEY, OPENAI_API_KEY, or CLAUDE_API_KEY)"
        )

    # Check AWS credentials (optional for local development)
    aws_creds = [
        os.getenv("AWS_ACCESS_KEY_ID"),
        os.getenv("AWS_SECRET_ACCESS_KEY"),
        os.getenv("AWS_PROFILE"),
    ]

    if any(aws_creds):
        print("✅ AWS credentials: configured")
    else:
        print("⚠️  AWS credentials: not configured (optional for local development)")

    return issues


def check_sample_data():
    """Check sample data exists"""
    sample_path = Path("data/samples/sample-schedule.pdf")

    if sample_path.exists():
        print(f"✅ Sample PDF: {sample_path}")
        return True
    else:
        print(f"❌ Sample PDF: {sample_path} not found")
        return False


def main():
    """Run all validation checks"""
    print("🔍 Environment Validation")
    print("=" * 40)

    all_good = True

    # Check Python version
    if not check_python_version():
        all_good = False

    # Check environment variables
    issues = check_environment_variables()
    if issues:
        all_good = False
        for issue in issues:
            print(f"❌ {issue}")

    # Check sample data
    if not check_sample_data():
        all_good = False

    print("=" * 40)

    if all_good:
        print("✅ Environment: ready for development")
        return 0
    else:
        print("❌ Environment: issues found")
        print("\nTo fix:")
        print("1. Configure AWS SSO authentication")
        print("2. Ensure Bedrock access is enabled")
        return 1


if __name__ == "__main__":
    sys.exit(main())
