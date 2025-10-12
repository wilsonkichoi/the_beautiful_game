"""
Unit tests for Soccer Analytics Agent.

Requirements tested:
    - 1.1: Strands Agent initialization with Claude Sonnet 4.5
    - 1.4: Agent query processing
    - 2.1: Team analysis functionality
    - 2.2: Structured response format
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from soccer_agent import SoccerAnalyticsAgent, create_agent
from config import Config


# Sample game data for testing
SAMPLE_GAMES = [
    {
        "date": "Saturday, September 06, 2025",
        "time": "10:50AM PDT",
        "home_team": "FC Premier (CA) B2014 HB - Black",
        "away_team": "Strikers FC Irvine 2014 Faye",
        "result": "4-4",
        "location": "Marina High School"
    },
    {
        "date": "Sunday, October 05, 2025",
        "time": "12:25PM PDT",
        "home_team": "Culture FC B14 Blue",
        "away_team": "Laguna Beach Football Club LBFC B14 Black",
        "result": "",
        "location": "La Quinta High School"
    }
]


class TestSoccerAnalyticsAgent:
    """Test suite for SoccerAnalyticsAgent class."""
    
    @patch('soccer_agent.Agent')
    @patch('soccer_agent.BedrockModel')
    def test_agent_initialization_claude(self, mock_bedrock, mock_agent):
        """Test agent initialization with Claude Sonnet 4.5."""
        # Setup mocks
        mock_model = Mock()
        mock_bedrock.return_value = mock_model
        mock_agent_instance = Mock()
        mock_agent.return_value = mock_agent_instance
        
        # Create agent
        agent = SoccerAnalyticsAgent()
        
        # Verify Bedrock model was created with correct parameters
        mock_bedrock.assert_called_once()
        call_kwargs = mock_bedrock.call_args[1]
        assert call_kwargs['model_id'] == "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
        assert call_kwargs['temperature'] == 0.0
        assert call_kwargs['max_tokens'] == 5000
        
        # Verify Strands agent was created
        mock_agent.assert_called_once()
        assert agent.llm_provider == "claude"
    
    @patch('soccer_agent.Agent')
    @patch('soccer_agent.BedrockModel')
    def test_agent_initialization_with_provider_override(self, mock_bedrock, mock_agent):
        """Test agent initialization with provider override."""
        mock_model = Mock()
        mock_bedrock.return_value = mock_model
        mock_agent_instance = Mock()
        mock_agent.return_value = mock_agent_instance
        
        # Create agent with provider override
        agent = SoccerAnalyticsAgent(llm_provider="claude")
        
        assert agent.llm_provider == "claude"
        mock_bedrock.assert_called_once()
    
    @patch('soccer_agent.Agent')
    @patch('soccer_agent.BedrockModel')
    @patch('soccer_agent.DataManager')
    def test_analyze_query_with_provided_data(self, mock_data_manager, mock_bedrock, mock_agent):
        """Test query analysis with provided game data."""
        # Setup mocks
        mock_model = Mock()
        mock_bedrock.return_value = mock_model
        
        mock_agent_instance = Mock()
        # Mock the __call__ method to return a string
        mock_agent_instance.return_value = "Culture FC is likely to win based on recent form."
        mock_agent.return_value = mock_agent_instance
        
        # Create agent and analyze query
        agent = SoccerAnalyticsAgent()
        result = agent.analyze_query(
            "predict next LBFC game",
            games_data=SAMPLE_GAMES
        )
        
        # Verify result structure
        assert "query" in result
        assert "result" in result
        assert "timestamp" in result
        assert "llm_provider" in result
        
        assert result["query"] == "predict next LBFC game"
        assert result["llm_provider"] == "claude"
        assert "Culture FC" in result["result"]
        
        # Verify agent was called (via __call__)
        mock_agent_instance.assert_called_once()
    
    @patch('soccer_agent.Agent')
    @patch('soccer_agent.BedrockModel')
    @patch('soccer_agent.DataManager')
    def test_analyze_query_fetches_latest_data(self, mock_data_manager, mock_bedrock, mock_agent):
        """Test query analysis fetches latest data when not provided."""
        # Setup mocks
        mock_model = Mock()
        mock_bedrock.return_value = mock_model
        
        mock_agent_instance = Mock()
        # Mock the __call__ method to return a string
        mock_agent_instance.return_value = "Analysis result"
        mock_agent.return_value = mock_agent_instance
        
        mock_dm_instance = Mock()
        mock_dm_instance.get_latest_games_data.return_value = SAMPLE_GAMES
        mock_data_manager.return_value = mock_dm_instance
        
        # Create agent and analyze query without providing data
        agent = SoccerAnalyticsAgent()
        result = agent.analyze_query("test query")
        
        # Verify data was fetched
        mock_dm_instance.get_latest_games_data.assert_called_once()
        assert "result" in result
        assert "timestamp" in result
    
    @patch('soccer_agent.Agent')
    @patch('soccer_agent.BedrockModel')
    def test_analyze_query_no_data_raises_error(self, mock_bedrock, mock_agent):
        """Test query analysis raises error when no data available."""
        # Setup mocks
        mock_model = Mock()
        mock_bedrock.return_value = mock_model
        
        mock_agent_instance = Mock()
        mock_agent.return_value = mock_agent_instance
        
        # Create agent with mock data manager that returns no data
        agent = SoccerAnalyticsAgent()
        with patch.object(agent.data_manager, 'get_latest_games_data', return_value=None):
            with pytest.raises(ValueError, match="No game data available"):
                agent.analyze_query("test query")
    
    @patch('soccer_agent.Agent', None)
    @patch('soccer_agent.BedrockModel', None)
    def test_agent_initialization_without_strands(self):
        """Test agent initialization fails gracefully without Strands."""
        agent = SoccerAnalyticsAgent()
        assert agent.agent is None
        
        with pytest.raises(ValueError, match="Agent not initialized"):
            agent.analyze_query("test query", games_data=SAMPLE_GAMES)
    
    @patch('soccer_agent.Agent')
    @patch('soccer_agent.BedrockModel')
    def test_create_agent_convenience_function(self, mock_bedrock, mock_agent):
        """Test convenience function for creating agent."""
        mock_model = Mock()
        mock_bedrock.return_value = mock_model
        mock_agent_instance = Mock()
        mock_agent.return_value = mock_agent_instance
        
        agent = create_agent()
        assert isinstance(agent, SoccerAnalyticsAgent)
        assert agent.llm_provider == "claude"
        
        agent_with_provider = create_agent(llm_provider="claude")
        assert agent_with_provider.llm_provider == "claude"
    
    def test_config_integration(self):
        """Test agent uses config correctly."""
        config = Config()
        
        # Verify config has required attributes
        assert hasattr(config, 'CLAUDE_MODEL')
        assert hasattr(config, 'GEMINI_MODEL')
        assert hasattr(config, 'OPENAI_MODEL')
        assert hasattr(config, 'SOCCER_ANALYST_SYSTEM_PROMPT')
        assert hasattr(config, 'LLM_FALLBACK_ORDER')
        
        # Verify model IDs match requirements
        assert config.CLAUDE_MODEL == "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
        assert config.GEMINI_MODEL == "gemini/gemini-2.5-pro"
        assert config.OPENAI_MODEL == "gpt-5"
        
        # Verify fallback order
        assert config.LLM_FALLBACK_ORDER == ["claude", "gemini", "openai"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
