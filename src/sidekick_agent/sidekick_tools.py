"""Tools for the Sidekick agent including browser automation and other utilities."""

import os
from typing import List, Tuple, Optional
from playwright.async_api import async_playwright, Browser, Playwright
from langchain_core.tools import Tool
from langchain_community.agent_toolkits import PlayWrightBrowserToolkit, FileManagementToolkit
from langchain_community.tools.wikipedia.tool import WikipediaQueryRun
from langchain_experimental.tools import PythonREPLTool
from langchain_community.utilities import GoogleSerperAPIWrapper, WikipediaAPIWrapper
from dotenv import load_dotenv
import requests

load_dotenv(override=True)

# Pushover configuration (optional)
pushover_token = os.getenv("PUSHOVER_TOKEN")
pushover_user = os.getenv("PUSHOVER_USER")
pushover_url = "https://api.pushover.net/1/messages.json"

# Google Search API (optional)
serper_api_key = os.getenv("SERPER_API_KEY")
serper = GoogleSerperAPIWrapper(serper_api_key=serper_api_key) if serper_api_key else None


async def playwright_tools() -> Tuple[List[Tool], Browser, Playwright]:
    """
    Initialize Playwright browser tools.
    
    Returns:
        Tuple of (tools list, browser instance, playwright instance)
    """
    playwright = await async_playwright().start()
    # Use headless mode in production/Docker
    headless = os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"
    browser = await playwright.chromium.launch(headless=headless)
    toolkit = PlayWrightBrowserToolkit.from_browser(async_browser=browser)
    return toolkit.get_tools(), browser, playwright


def push(text: str) -> str:
    """
    Send a push notification to the user via Pushover.
    
    Args:
        text: Message to send
        
    Returns:
        Success message
    """
    if not pushover_token or not pushover_user:
        return "Pushover credentials not configured. Skipping notification."
    
    try:
        requests.post(
            pushover_url,
            data={
                "token": pushover_token,
                "user": pushover_user,
                "message": text
            },
            timeout=5
        )
        return "Notification sent successfully"
    except Exception as e:
        return f"Failed to send notification: {str(e)}"


def get_file_tools(root_dir: str = "sandbox") -> List[Tool]:
    """
    Get file management tools.
    
    Args:
        root_dir: Root directory for file operations
        
    Returns:
        List of file management tools
    """
    toolkit = FileManagementToolkit(root_dir=root_dir)
    return toolkit.get_tools()


async def other_tools() -> List[Tool]:
    """
    Get additional tools for the Sidekick agent.
    
    Returns:
        List of additional tools
    """
    tools = []
    
    # Push notification tool
    push_tool = Tool(
        name="send_push_notification",
        func=push,
        description="Use this tool when you want to send a push notification to the user. "
                   "Input should be the message text you want to send."
    )
    tools.append(push_tool)
    
    # File management tools
    file_tools = get_file_tools()
    tools.extend(file_tools)
    
    # Search tool (if API key is configured)
    if serper:
        search_tool = Tool(
            name="search",
            func=serper.run,
            description="Use this tool when you want to get the results of an online web search. "
                       "Input should be the search query."
        )
        tools.append(search_tool)
    
    # Wikipedia tool
    wikipedia = WikipediaAPIWrapper()
    wiki_tool = WikipediaQueryRun(api_wrapper=wikipedia)
    tools.append(wiki_tool)
    
    # Python REPL tool
    python_repl = PythonREPLTool()
    tools.append(python_repl)
    
    return tools
