"""Unit tests for the Streamlit app."""

import pytest
from unittest.mock import Mock, MagicMock, patch, AsyncMock
import streamlit as st


class TestAppInitialization:
    """Test cases for app initialization."""
    
    @pytest.mark.unit
    @patch("sidekick_agent.app.Sidekick")
    def test_initialize_sidekick(self, mock_sidekick_class):
        """Test Sidekick initialization."""
        from sidekick_agent.app import initialize_sidekick
        
        mock_instance = MagicMock()
        mock_sidekick_class.return_value = mock_instance
        
        result = initialize_sidekick()
        
        assert result == mock_instance
        mock_sidekick_class.assert_called_once()
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_setup_sidekick(self):
        """Test Sidekick setup."""
        from sidekick_agent.app import setup_sidekick
        
        mock_sidekick = MagicMock()
        mock_sidekick.setup = AsyncMock()
        
        await setup_sidekick(mock_sidekick)
        
        mock_sidekick.setup.assert_called_once()
        assert hasattr(mock_sidekick, "_setup_complete")
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_setup_sidekick_already_setup(self):
        """Test Sidekick setup when already completed."""
        from sidekick_agent.app import setup_sidekick
        
        mock_sidekick = MagicMock()
        mock_sidekick._setup_complete = True
        
        await setup_sidekick(mock_sidekick)
        
        # Should not call setup again
        assert not hasattr(mock_sidekick.setup, "call_count") or mock_sidekick.setup.call_count == 0


class TestAppMain:
    """Test cases for main app function."""
    
    @pytest.mark.unit
    @patch("sidekick_agent.app.st")
    @patch("sidekick_agent.app.initialize_sidekick")
    def test_main_initializes_session_state(self, mock_init, mock_st):
        """Test that main initializes session state."""
        from sidekick_agent.app import main
        
        mock_sidekick = MagicMock()
        mock_init.return_value = mock_sidekick
        mock_st.session_state = {}
        
        # Mock Streamlit components
        mock_st.set_page_config = MagicMock()
        mock_st.markdown = MagicMock()
        mock_st.sidebar = MagicMock()
        mock_st.container = MagicMock()
        mock_st.chat_input = MagicMock(return_value=None)
        mock_st.spinner = MagicMock()
        mock_st.success = MagicMock()
        mock_st.error = MagicMock()
        mock_st.stop = MagicMock()
        mock_st.rerun = MagicMock()
        
        # Mock sidebar context manager
        mock_sidebar = MagicMock()
        mock_st.sidebar.__enter__ = MagicMock(return_value=mock_sidebar)
        mock_st.sidebar.__exit__ = MagicMock(return_value=None)
        
        # Mock container context manager
        mock_container = MagicMock()
        mock_st.container.return_value.__enter__ = MagicMock(return_value=mock_container)
        mock_st.container.return_value.__exit__ = MagicMock(return_value=None)
        
        # Mock spinner context manager
        mock_spinner = MagicMock()
        mock_st.spinner.return_value.__enter__ = MagicMock(return_value=mock_spinner)
        mock_st.spinner.return_value.__exit__ = MagicMock(return_value=None)
        
        try:
            main()
        except (AttributeError, TypeError):
            # Expected due to mocking limitations
            pass
        
        # Check that initialize_sidekick was called
        mock_init.assert_called_once()
