"""Core Sidekick agent implementation using LangGraph."""

from typing import Annotated, List, Any, Optional, Dict
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import uuid
import asyncio
from datetime import datetime
import logging

from sidekick_agent.sidekick_tools import playwright_tools, other_tools

load_dotenv(override=True)

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class State(TypedDict):
    """State for the Sidekick agent graph."""
    messages: Annotated[List[Any], add_messages]
    success_criteria: str
    feedback_on_work: Optional[str]
    success_criteria_met: bool
    user_input_needed: bool


class EvaluatorOutput(BaseModel):
    """Output from the evaluator node."""
    feedback: str = Field(description="Feedback on the assistant's response")
    success_criteria_met: bool = Field(description="Whether the success criteria have been met")
    user_input_needed: bool = Field(
        description="True if more input is needed from the user, or clarifications, or the assistant is stuck"
    )


class Sidekick:
    """Sidekick agent that uses LangGraph to complete tasks with tools."""
    
    def __init__(self, model: str = "gpt-4o-mini", sandbox_dir: str = "sandbox"):
        """
        Initialize the Sidekick agent.
        
        Args:
            model: OpenAI model to use
            sandbox_dir: Directory for file operations
        """
        self.model = model
        self.sandbox_dir = sandbox_dir
        self.worker_llm_with_tools = None
        self.evaluator_llm_with_output = None
        self.tools = None
        self.graph = None
        self.sidekick_id = str(uuid.uuid4())
        self.memory = MemorySaver()
        self.browser = None
        self.playwright = None
        logger.info(f"Initialized Sidekick agent with ID: {self.sidekick_id}")

    async def setup(self):
        """Set up the Sidekick agent with tools and graph."""
        try:
            logger.info("Setting up Sidekick agent...")
            self.tools, self.browser, self.playwright = await playwright_tools()
            additional_tools = await other_tools()
            self.tools.extend(additional_tools)
            logger.info(f"Loaded {len(self.tools)} tools")
            
            worker_llm = ChatOpenAI(model=self.model)
            self.worker_llm_with_tools = worker_llm.bind_tools(self.tools)
            
            evaluator_llm = ChatOpenAI(model=self.model)
            self.evaluator_llm_with_output = evaluator_llm.with_structured_output(EvaluatorOutput)
            
            await self.build_graph()
            logger.info("Sidekick agent setup complete")
        except Exception as e:
            logger.error(f"Error setting up Sidekick agent: {e}")
            raise

    def worker(self, state: State) -> Dict[str, Any]:
        """
        Worker node that processes user requests and uses tools.
        
        Args:
            state: Current state
            
        Returns:
            Updated state with worker response
        """
        system_message = f"""You are a helpful assistant that can use tools to complete tasks.
You keep working on a task until either you have a question or clarification for the user, or the success criteria is met.
You have many tools to help you, including tools to browse the internet, navigating and retrieving web pages.
You have a tool to run python code, but note that you would need to include a print() statement if you wanted to receive output.
The current date and time is {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

This is the success criteria:
{state["success_criteria"]}
You should reply either with a question for the user about this assignment, or with your final response.
If you have a question for the user, you need to reply by clearly stating your question. An example might be:

Question: please clarify whether you want a summary or a detailed answer

If you've finished, reply with the final answer, and don't ask a question; simply reply with the answer.
"""

        if state.get("feedback_on_work"):
            system_message += f"""
Previously you thought you completed the assignment, but your reply was rejected because the success criteria was not met.
Here is the feedback on why this was rejected:
{state["feedback_on_work"]}
With this feedback, please continue the assignment, ensuring that you meet the success criteria or have a question for the user."""

        # Update or add system message
        messages = state["messages"]
        found_system_message = False
        for message in messages:
            if isinstance(message, SystemMessage):
                message.content = system_message
                found_system_message = True

        if not found_system_message:
            messages = [SystemMessage(content=system_message)] + messages

        # Invoke the LLM with tools
        try:
            response = self.worker_llm_with_tools.invoke(messages)
            return {"messages": [response]}
        except Exception as e:
            logger.error(f"Error in worker node: {e}")
            error_message = AIMessage(content=f"I encountered an error: {str(e)}")
            return {"messages": [error_message]}

    def worker_router(self, state: State) -> str:
        """
        Route worker output to either tools or evaluator.
        
        Args:
            state: Current state
            
        Returns:
            Next node name
        """
        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        else:
            return "evaluator"

    def format_conversation(self, messages: List[Any]) -> str:
        """
        Format conversation history as a string.
        
        Args:
            messages: List of messages
            
        Returns:
            Formatted conversation string
        """
        conversation = "Conversation history:\n\n"
        for message in messages:
            if isinstance(message, HumanMessage):
                conversation += f"User: {message.content}\n"
            elif isinstance(message, AIMessage):
                text = message.content or "[Tools use]"
                conversation += f"Assistant: {text}\n"
        return conversation

    def evaluator(self, state: State) -> State:
        """
        Evaluate whether the task has been completed successfully.
        
        Args:
            state: Current state
            
        Returns:
            Updated state with evaluation results
        """
        last_response = state["messages"][-1].content

        system_message = """You are an evaluator that determines if a task has been completed successfully by an Assistant.
Assess the Assistant's last response based on the given criteria. Respond with your feedback, and with your decision on whether the success criteria has been met,
and whether more input is needed from the user."""

        user_message = f"""You are evaluating a conversation between the User and Assistant. You decide what action to take based on the last response from the Assistant.

The entire conversation with the assistant, with the user's original request and all replies, is:
{self.format_conversation(state["messages"])}

The success criteria for this assignment is:
{state["success_criteria"]}

And the final response from the Assistant that you are evaluating is:
{last_response}

Respond with your feedback, and decide if the success criteria is met by this response.
Also, decide if more user input is required, either because the assistant has a question, needs clarification, or seems to be stuck and unable to answer without help.

The Assistant has access to a tool to write files. If the Assistant says they have written a file, then you can assume they have done so.
Overall you should give the Assistant the benefit of the doubt if they say they've done something. But you should reject if you feel that more work should go into this.

"""
        if state["feedback_on_work"]:
            user_message += f"Also, note that in a prior attempt from the Assistant, you provided this feedback: {state['feedback_on_work']}\n"
            user_message += "If you're seeing the Assistant repeating the same mistakes, then consider responding that user input is required."

        evaluator_messages = [
            SystemMessage(content=system_message),
            HumanMessage(content=user_message),
        ]

        try:
            eval_result = self.evaluator_llm_with_output.invoke(evaluator_messages)
            new_state = {
                "messages": [
                    AIMessage(
                        content=f"Evaluator Feedback on this answer: {eval_result.feedback}"
                    )
                ],
                "feedback_on_work": eval_result.feedback,
                "success_criteria_met": eval_result.success_criteria_met,
                "user_input_needed": eval_result.user_input_needed,
            }
            return new_state
        except Exception as e:
            logger.error(f"Error in evaluator node: {e}")
            # Default to needing user input on error
            return {
                "messages": [
                    AIMessage(content=f"Evaluator encountered an error: {str(e)}")
                ],
                "feedback_on_work": f"Error: {str(e)}",
                "success_criteria_met": False,
                "user_input_needed": True,
            }

    def route_based_on_evaluation(self, state: State) -> str:
        """
        Route based on evaluation results.
        
        Args:
            state: Current state
            
        Returns:
            Next node name
        """
        if state["success_criteria_met"] or state["user_input_needed"]:
            return "END"
        else:
            return "worker"

    async def build_graph(self):
        """Build the LangGraph state graph."""
        graph_builder = StateGraph(State)

        # Add nodes
        graph_builder.add_node("worker", self.worker)
        graph_builder.add_node("tools", ToolNode(tools=self.tools))
        graph_builder.add_node("evaluator", self.evaluator)

        # Add edges
        graph_builder.add_conditional_edges(
            "worker", self.worker_router, {"tools": "tools", "evaluator": "evaluator"}
        )
        graph_builder.add_edge("tools", "worker")
        graph_builder.add_conditional_edges(
            "evaluator", self.route_based_on_evaluation, {"worker": "worker", "END": END}
        )
        graph_builder.add_edge(START, "worker")

        # Compile the graph
        self.graph = graph_builder.compile(checkpointer=self.memory)
        logger.info("Graph built successfully")

    async def run_superstep(self, message: str, success_criteria: str, history: List[Dict]) -> List[Dict]:
        """
        Run a single interaction step with the agent.
        
        Args:
            message: User message
            success_criteria: Success criteria for the task
            history: Conversation history
            
        Returns:
            Updated conversation history
        """
        config = {"configurable": {"thread_id": self.sidekick_id}}

        state = {
            "messages": [HumanMessage(content=message)],
            "success_criteria": success_criteria or "The answer should be clear and accurate",
            "feedback_on_work": None,
            "success_criteria_met": False,
            "user_input_needed": False,
        }
        
        try:
            result = await self.graph.ainvoke(state, config=config)
            user = {"role": "user", "content": message}
            # Get the last assistant message (before evaluator feedback)
            assistant_messages = [msg for msg in result["messages"] if isinstance(msg, AIMessage)]
            reply_content = assistant_messages[-2].content if len(assistant_messages) >= 2 else assistant_messages[-1].content
            reply = {"role": "assistant", "content": reply_content}
            
            # Get evaluator feedback if available
            feedback_content = result["messages"][-1].content if result["messages"] else ""
            feedback = {"role": "assistant", "content": feedback_content}
            
            return history + [user, reply, feedback]
        except Exception as e:
            logger.error(f"Error running superstep: {e}")
            user = {"role": "user", "content": message}
            error_reply = {"role": "assistant", "content": f"I encountered an error: {str(e)}"}
            return history + [user, error_reply]

    def cleanup(self):
        """Clean up resources (browser, playwright)."""
        if self.browser or self.playwright:
            try:
                loop = asyncio.get_running_loop()
                if self.browser:
                    loop.create_task(self.browser.close())
                if self.playwright:
                    loop.create_task(self.playwright.stop())
            except RuntimeError:
                # If no loop is running, do a direct run
                if self.browser:
                    asyncio.run(self.browser.close())
                if self.playwright:
                    asyncio.run(self.playwright.stop())
            logger.info("Cleanup completed")
