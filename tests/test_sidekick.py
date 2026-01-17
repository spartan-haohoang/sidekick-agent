"""Unit tests for the Sidekick agent."""

import pytest
from unittest.mock import Mock, MagicMock, AsyncMock, patch
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from sidekick_agent.sidekick import Sidekick, State, EvaluatorOutput


class TestSidekickInitialization:
    """Test cases for Sidekick initialization."""
    
    @pytest.mark.unit
    def test_initialization_with_defaults(self, sidekick_instance):
        """Test Sidekick initialization with default parameters."""
        assert sidekick_instance.model == "gpt-4o-mini"
        assert sidekick_instance.sandbox_dir == "sandbox"
        assert sidekick_instance.graph is None
        assert sidekick_instance.tools is None
        assert sidekick_instance.sidekick_id is not None
    
    @pytest.mark.unit
    def test_initialization_with_custom_model(self, test_sandbox_dir, mock_openai_client):
        """Test Sidekick initialization with custom model."""
        sidekick = Sidekick(model="gpt-4o", sandbox_dir=test_sandbox_dir)
        assert sidekick.model == "gpt-4o"
    
    @pytest.mark.unit
    def test_initialization_with_custom_sandbox(self, tmp_path, mock_openai_client):
        """Test Sidekick initialization with custom sandbox directory."""
        custom_sandbox = str(tmp_path / "custom_sandbox")
        sidekick = Sidekick(sandbox_dir=custom_sandbox)
        assert sidekick.sandbox_dir == custom_sandbox


class TestSidekickSetup:
    """Test cases for Sidekick setup."""
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_setup_success(self, sidekick_instance, mock_playwright_tools, mock_other_tools):
        """Test successful Sidekick setup."""
        with patch("sidekick_agent.sidekick.playwright_tools", mock_playwright_tools):
            with patch("sidekick_agent.sidekick.other_tools", mock_other_tools):
                await sidekick_instance.setup()
                
                assert sidekick_instance.tools is not None
                assert sidekick_instance.worker_llm_with_tools is not None
                assert sidekick_instance.evaluator_llm_with_output is not None
                assert sidekick_instance.graph is not None
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_setup_failure(self, sidekick_instance):
        """Test Sidekick setup failure handling."""
        with patch("sidekick_agent.sidekick.playwright_tools", side_effect=Exception("Setup error")):
            with pytest.raises(Exception):
                await sidekick_instance.setup()


class TestSidekickWorker:
    """Test cases for Sidekick worker node."""
    
    @pytest.mark.unit
    def test_worker_with_simple_message(self, sidekick_instance, mock_openai_client):
        """Test worker node with a simple message."""
        # Setup
        sidekick_instance.worker_llm_with_tools = mock_openai_client
        mock_response = MagicMock()
        mock_response.content = "Test response"
        mock_response.tool_calls = None
        mock_openai_client.invoke.return_value = mock_response
        
        state: State = {
            "messages": [HumanMessage(content="Hello")],
            "success_criteria": "Answer clearly",
            "feedback_on_work": None,
            "success_criteria_met": False,
            "user_input_needed": False,
        }
        
        # Execute
        result = sidekick_instance.worker(state)
        
        # Assert
        assert "messages" in result
        assert len(result["messages"]) == 1
        mock_openai_client.invoke.assert_called_once()
    
    @pytest.mark.unit
    def test_worker_with_feedback(self, sidekick_instance, mock_openai_client):
        """Test worker node with feedback on previous work."""
        sidekick_instance.worker_llm_with_tools = mock_openai_client
        mock_response = MagicMock()
        mock_response.content = "Updated response"
        mock_response.tool_calls = None
        mock_openai_client.invoke.return_value = mock_response
        
        state: State = {
            "messages": [HumanMessage(content="Hello")],
            "success_criteria": "Answer clearly",
            "feedback_on_work": "Previous answer was incomplete",
            "success_criteria_met": False,
            "user_input_needed": False,
        }
        
        result = sidekick_instance.worker(state)
        
        assert "messages" in result
        # Check that feedback was included in system message
        call_args = mock_openai_client.invoke.call_args[0][0]
        assert any("feedback" in str(msg.content).lower() for msg in call_args if isinstance(msg, SystemMessage))


class TestSidekickWorkerRouter:
    """Test cases for worker router."""
    
    @pytest.mark.unit
    def test_worker_router_with_tool_calls(self, sidekick_instance):
        """Test worker router when tool calls are present."""
        mock_message = MagicMock()
        mock_message.tool_calls = [MagicMock()]
        
        state: State = {
            "messages": [mock_message],
            "success_criteria": "Test",
            "feedback_on_work": None,
            "success_criteria_met": False,
            "user_input_needed": False,
        }
        
        result = sidekick_instance.worker_router(state)
        assert result == "tools"
    
    @pytest.mark.unit
    def test_worker_router_without_tool_calls(self, sidekick_instance):
        """Test worker router when no tool calls are present."""
        mock_message = MagicMock()
        mock_message.tool_calls = None
        
        state: State = {
            "messages": [mock_message],
            "success_criteria": "Test",
            "feedback_on_work": None,
            "success_criteria_met": False,
            "user_input_needed": False,
        }
        
        result = sidekick_instance.worker_router(state)
        assert result == "evaluator"


class TestSidekickEvaluator:
    """Test cases for Sidekick evaluator."""
    
    @pytest.mark.unit
    def test_evaluator_success(self, sidekick_instance, mock_openai_client):
        """Test evaluator with successful evaluation."""
        sidekick_instance.evaluator_llm_with_output = mock_openai_client
        
        mock_eval_result = EvaluatorOutput(
            feedback="Good answer",
            success_criteria_met=True,
            user_input_needed=False
        )
        mock_openai_client.invoke.return_value = mock_eval_result
        
        state: State = {
            "messages": [
                HumanMessage(content="What is Python?"),
                AIMessage(content="Python is a programming language")
            ],
            "success_criteria": "Answer clearly",
            "feedback_on_work": None,
            "success_criteria_met": False,
            "user_input_needed": False,
        }
        
        result = sidekick_instance.evaluator(state)
        
        assert result["success_criteria_met"] is True
        assert result["feedback_on_work"] == "Good answer"
        assert "messages" in result
    
    @pytest.mark.unit
    def test_evaluator_with_error(self, sidekick_instance, mock_openai_client):
        """Test evaluator error handling."""
        sidekick_instance.evaluator_llm_with_output = mock_openai_client
        mock_openai_client.invoke.side_effect = Exception("Evaluation error")
        
        state: State = {
            "messages": [AIMessage(content="Test")],
            "success_criteria": "Test",
            "feedback_on_work": None,
            "success_criteria_met": False,
            "user_input_needed": False,
        }
        
        result = sidekick_instance.evaluator(state)
        
        assert result["success_criteria_met"] is False
        assert result["user_input_needed"] is True
        assert "error" in result["feedback_on_work"].lower()


class TestSidekickRouteBasedOnEvaluation:
    """Test cases for routing based on evaluation."""
    
    @pytest.mark.unit
    def test_route_to_end_when_criteria_met(self, sidekick_instance):
        """Test routing to END when success criteria is met."""
        state: State = {
            "messages": [],
            "success_criteria": "Test",
            "feedback_on_work": None,
            "success_criteria_met": True,
            "user_input_needed": False,
        }
        
        result = sidekick_instance.route_based_on_evaluation(state)
        assert result == "END"
    
    @pytest.mark.unit
    def test_route_to_end_when_user_input_needed(self, sidekick_instance):
        """Test routing to END when user input is needed."""
        state: State = {
            "messages": [],
            "success_criteria": "Test",
            "feedback_on_work": None,
            "success_criteria_met": False,
            "user_input_needed": True,
        }
        
        result = sidekick_instance.route_based_on_evaluation(state)
        assert result == "END"
    
    @pytest.mark.unit
    def test_route_to_worker_when_continuing(self, sidekick_instance):
        """Test routing to worker when continuing work."""
        state: State = {
            "messages": [],
            "success_criteria": "Test",
            "feedback_on_work": None,
            "success_criteria_met": False,
            "user_input_needed": False,
        }
        
        result = sidekick_instance.route_based_on_evaluation(state)
        assert result == "worker"


class TestSidekickFormatConversation:
    """Test cases for conversation formatting."""
    
    @pytest.mark.unit
    def test_format_conversation(self, sidekick_instance):
        """Test conversation formatting."""
        messages = [
            HumanMessage(content="Hello"),
            AIMessage(content="Hi there!"),
            HumanMessage(content="How are you?"),
            AIMessage(content="I'm doing well")
        ]
        
        result = sidekick_instance.format_conversation(messages)
        
        assert "User: Hello" in result
        assert "Assistant: Hi there!" in result
        assert "User: How are you?" in result
        assert "Assistant: I'm doing well" in result


class TestSidekickRunSuperstep:
    """Test cases for run_superstep method."""
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_run_superstep_success(self, sidekick_instance):
        """Test successful run_superstep execution."""
        # Mock the graph
        mock_graph = AsyncMock()
        mock_result = {
            "messages": [
                HumanMessage(content="User message"),
                AIMessage(content="Assistant response"),
                AIMessage(content="Evaluator feedback")
            ]
        }
        mock_graph.ainvoke = AsyncMock(return_value=mock_result)
        sidekick_instance.graph = mock_graph
        
        history = []
        result = await sidekick_instance.run_superstep(
            "Test message",
            "Success criteria",
            history
        )
        
        assert len(result) > len(history)
        assert any(msg["role"] == "user" for msg in result)
        assert any(msg["role"] == "assistant" for msg in result)
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_run_superstep_with_error(self, sidekick_instance):
        """Test run_superstep error handling."""
        mock_graph = AsyncMock()
        mock_graph.ainvoke = AsyncMock(side_effect=Exception("Graph error"))
        sidekick_instance.graph = mock_graph
        
        history = []
        result = await sidekick_instance.run_superstep(
            "Test message",
            "Success criteria",
            history
        )
        
        assert len(result) > len(history)
        assert any("error" in msg["content"].lower() for msg in result if msg["role"] == "assistant")


class TestSidekickCleanup:
    """Test cases for cleanup method."""
    
    @pytest.mark.unit
    def test_cleanup_with_browser(self, sidekick_instance):
        """Test cleanup with browser instance."""
        mock_browser = AsyncMock()
        mock_playwright = AsyncMock()
        sidekick_instance.browser = mock_browser
        sidekick_instance.playwright = mock_playwright
        
        sidekick_instance.cleanup()
        
        # Cleanup should be called (either directly or via asyncio.run)
        # The exact behavior depends on whether an event loop is running
        # This test mainly ensures the method doesn't crash
    
    @pytest.mark.unit
    def test_cleanup_without_resources(self, sidekick_instance):
        """Test cleanup without any resources."""
        sidekick_instance.browser = None
        sidekick_instance.playwright = None
        
        # Should not raise an error
        sidekick_instance.cleanup()
