"""
Simple tests for configuration module.
"""

import os
from src.config import Config, LocalConfig


def test_config_defaults():
    """Test that config has sensible defaults."""
    config = Config()

    assert config.DEFAULT_LLM_PROVIDER == "claude"
    assert config.GLOBAL_RATE_LIMIT == 10
    assert config.DEFAULT_BUDGET_LIMIT == 50.0
    assert config.DYNAMODB_TABLE_NAME == "GameData"


def test_config_environment_variables():
    """Test that config reads from environment variables."""
    # Set test environment variables
    os.environ["BUDGET_LIMIT"] = "100.0"
    os.environ["RATE_LIMIT_PER_MINUTE"] = "20"

    config = Config()

    assert config.budget_limit == 100.0
    assert config.rate_limit == 20

    # Clean up
    del os.environ["BUDGET_LIMIT"]
    del os.environ["RATE_LIMIT_PER_MINUTE"]


def test_local_config():
    """Test local config overrides."""
    local_config = LocalConfig()

    assert local_config.test_output_dir == "test_output"
    assert "sample-schedule.pdf" in local_config.sample_pdf_path
