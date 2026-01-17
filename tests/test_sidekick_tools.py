"""Unit tests for Sidekick tools."""

import pytest
from unittest.mock import Mock, MagicMock, AsyncMock, patch
from sidekick_agent.sidekick_tools import push, get_file_tools, other_tools, playwright_tools


class TestPushNotification:
    """Test cases for push notification function."""
    
    @pytest.mark.unit
    @patch("sidekick_agent.sidekick_tools.requests.post")
    @patch.dict("os.environ", {"PUSHOVER_TOKEN": "test_token", "PUSHOVER_USER": "test_user"})
    def test_push_success(self, mock_post):
        """Test successful push notification."""
        mock_response = MagicMock()
        mock_post.return_value = mock_response
        
        result = push("Test message")
        
        assert "success" in result.lower()
        mock_post.assert_called_once()
    
    @pytest.mark.unit
    @patch("sidekick_agent.sidekick_tools.requests.post")
    @patch.dict("os.environ", {}, clear=True)
    def test_push_missing_credentials(self, mock_post):
        """Test push notification with missing credentials."""
        result = push("Test message")
        
        assert "not configured" in result.lower()
        mock_post.assert_not_called()
    
    @pytest.mark.unit
    @patch("sidekick_agent.sidekick_tools.requests.post")
    @patch.dict("os.environ", {"PUSHOVER_TOKEN": "test_token", "PUSHOVER_USER": "test_user"})
    def test_push_with_error(self, mock_post):
        """Test push notification with error."""
        mock_post.side_effect = Exception("Network error")
        
        result = push("Test message")
        
        assert "failed" in result.lower()
        assert "error" in result.lower()


class TestGetFileTools:
    """Test cases for file tools."""
    
    @pytest.mark.unit
    def test_get_file_tools_default(self):
        """Test getting file tools with default directory."""
        tools = get_file_tools()
        
        assert isinstance(tools, list)
        assert len(tools) > 0
    
    @pytest.mark.unit
    def test_get_file_tools_custom_dir(self, tmp_path):
        """Test getting file tools with custom directory."""
        custom_dir = str(tmp_path / "custom")
        tools = get_file_tools(root_dir=custom_dir)
        
        assert isinstance(tools, list)
        assert len(tools) > 0


class TestOtherTools:
    """Test cases for other_tools function."""
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_other_tools_returns_list(self):
        """Test that other_tools returns a list of tools."""
        tools = await other_tools()
        
        assert isinstance(tools, list)
        assert len(tools) > 0
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_other_tools_includes_push_tool(self):
        """Test that other_tools includes push notification tool."""
        tools = await other_tools()
        
        tool_names = [tool.name for tool in tools]
        assert "send_push_notification" in tool_names
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_other_tools_includes_python_repl(self):
        """Test that other_tools includes Python REPL tool."""
        tools = await other_tools()
        
        # Python REPL tool might have different names, check for any Python-related tool
        tool_descriptions = [tool.description.lower() for tool in tools]
        assert any("python" in desc for desc in tool_descriptions)


class TestPlaywrightTools:
    """Test cases for Playwright tools."""
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    @patch("sidekick_agent.sidekick_tools.async_playwright")
    async def test_playwright_tools_success(self, mock_async_playwright):
        """Test successful Playwright tools initialization."""
        # Mock Playwright
        mock_playwright_instance = AsyncMock()
        mock_browser = AsyncMock()
        mock_context = AsyncMock()
        mock_page = AsyncMock()
        
        mock_playwright_instance.start = AsyncMock(return_value=mock_playwright_instance)
        mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
        mock_browser.new_context = AsyncMock(return_value=mock_context)
        mock_context.new_page = AsyncMock(return_value=mock_page)
        
        mock_async_playwright.return_value = mock_playwright_instance
        
        # Mock PlayWrightBrowserToolkit
        with patch("sidekick_agent.sidekick_tools.PlayWrightBrowserToolkit") as mock_toolkit:
            mock_toolkit_instance = MagicMock()
            mock_toolkit_instance.get_tools.return_value = [MagicMock(), MagicMock()]
            mock_toolkit.from_browser.return_value = mock_toolkit_instance
            
            tools, browser, playwright = await playwright_tools()
            
            assert isinstance(tools, list)
            assert browser is not None
            assert playwright is not None
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    @patch("sidekick_agent.sidekick_tools.async_playwright")
    async def test_playwright_tools_headless_mode(self, mock_async_playwright, monkeypatch):
        """Test Playwright tools with headless mode."""
        monkeypatch.setenv("PLAYWRIGHT_HEADLESS", "true")
        
        mock_playwright_instance = AsyncMock()
        mock_browser = AsyncMock()
        
        mock_playwright_instance.start = AsyncMock(return_value=mock_playwright_instance)
        mock_playwright_instance.chromium.launch = AsyncMock(return_value=mock_browser)
        
        mock_async_playwright.return_value = mock_playwright_instance
        
        with patch("sidekick_agent.sidekick_tools.PlayWrightBrowserToolkit") as mock_toolkit:
            mock_toolkit_instance = MagicMock()
            mock_toolkit_instance.get_tools.return_value = []
            mock_toolkit.from_browser.return_value = mock_toolkit_instance
            
            await playwright_tools()
            
            # Check that launch was called with headless=True
            call_args = mock_playwright_instance.chromium.launch.call_args
            assert call_args[1]["headless"] is True
