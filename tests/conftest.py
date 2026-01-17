"""Pytest configuration and fixtures."""

import pytest
import os
from pathlib import Path
from unittest.mock import Mock, MagicMock, AsyncMock, patch
from sidekick_agent.sidekick import Sidekick


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI client."""
    with patch("sidekick_agent.sidekick.ChatOpenAI") as mock:
        mock_instance = MagicMock()
        mock.return_value = mock_instance
        
        # Mock the bind_tools and with_structured_output methods
        mock_instance.bind_tools.return_value = mock_instance
        mock_instance.with_structured_output.return_value = mock_instance
        
        yield mock_instance


@pytest.fixture
def test_sandbox_dir(tmp_path):
    """Create a temporary sandbox directory for testing."""
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    return str(sandbox)


@pytest.fixture
def sample_history():
    """Sample conversation history for testing."""
    return [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi! How can I help you?"}
    ]


@pytest.fixture
def mock_playwright_tools():
    """Mock Playwright tools."""
    async def mock_playwright():
        mock_browser = AsyncMock()
        mock_playwright_instance = AsyncMock()
        mock_tools = [MagicMock(), MagicMock()]
        return mock_tools, mock_browser, mock_playwright_instance
    
    return mock_playwright


@pytest.fixture
def mock_other_tools():
    """Mock other tools."""
    async def mock_tools():
        return [MagicMock(), MagicMock()]
    
    return mock_tools


@pytest.fixture
def sidekick_instance(mock_openai_client, test_sandbox_dir):
    """Create a Sidekick instance for testing."""
    return Sidekick(model="gpt-4o-mini", sandbox_dir=test_sandbox_dir)


@pytest.fixture(autouse=True)
def set_env_vars(monkeypatch):
    """Set environment variables for testing."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("PLAYWRIGHT_HEADLESS", "true")
