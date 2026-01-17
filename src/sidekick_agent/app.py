"""Streamlit UI for the Sidekick Agent."""

import streamlit as st
import asyncio
import logging
from pathlib import Path
from sidekick_agent.sidekick import Sidekick

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Sidekick Personal Co-Worker",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better UI
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #1f77b4;
        color: white;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #1565c0;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_resource
def initialize_sidekick():
    """Initialize and cache the Sidekick agent."""
    import os
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    sidekick = Sidekick(model=model)
    return sidekick


async def setup_sidekick(sidekick):
    """Set up the Sidekick agent asynchronously."""
    if not hasattr(sidekick, "_setup_complete"):
        await sidekick.setup()
        sidekick._setup_complete = True


def main():
    """Main Streamlit application."""
    st.markdown('<div class="main-header">🤖 Sidekick Personal Co-Worker</div>', unsafe_allow_html=True)
    
    # Initialize session state
    if "sidekick" not in st.session_state:
        try:
            st.session_state.sidekick = initialize_sidekick()
            st.session_state.setup_done = False
        except Exception as e:
            st.error(f"Failed to initialize Sidekick: {e}")
            st.stop()
    
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    if "success_criteria" not in st.session_state:
        st.session_state.success_criteria = ""
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Success criteria input
        st.subheader("Success Criteria")
        success_criteria = st.text_area(
            "What are your success criteria?",
            value=st.session_state.success_criteria,
            height=100,
            help="Define what success looks like for your task"
        )
        st.session_state.success_criteria = success_criteria
        
        # Model selection
        import os
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        st.info(f"Using model: {model}")
        
        # Reset button
        if st.button("🔄 Reset Conversation", type="secondary"):
            st.session_state.messages = []
            st.session_state.success_criteria = ""
            if hasattr(st.session_state.sidekick, "_setup_complete"):
                st.session_state.sidekick.cleanup()
                delattr(st.session_state.sidekick, "_setup_complete")
            st.rerun()
        
        # Info section
        st.markdown("---")
        st.markdown("### 📖 About")
        st.markdown("""
        Sidekick is your personal AI co-worker powered by LangGraph.
        It can:
        - Browse the web
        - Run Python code
        - Search Wikipedia
        - Manage files
        - And much more!
        """)
    
    # Setup Sidekick if not already done
    if not st.session_state.setup_done:
        with st.spinner("Setting up Sidekick agent..."):
            try:
                asyncio.run(setup_sidekick(st.session_state.sidekick))
                st.session_state.setup_done = True
                st.success("Sidekick is ready!")
            except Exception as e:
                st.error(f"Failed to setup Sidekick: {e}")
                logger.error(f"Setup error: {e}", exc_info=True)
                st.stop()
    
    # Display chat messages
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
    
    # Chat input
    if prompt := st.chat_input("Your request to the Sidekick"):
        # Add user message to chat
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Get response from Sidekick
        with st.chat_message("assistant"):
            with st.spinner("Sidekick is thinking..."):
                try:
                    # Convert messages to format expected by Sidekick
                    history = []
                    for msg in st.session_state.messages[:-1]:  # Exclude the current message
                        if msg["role"] in ["user", "assistant"]:
                            history.append(msg)
                    
                    # Run the agent
                    results = asyncio.run(
                        st.session_state.sidekick.run_superstep(
                            prompt,
                            st.session_state.success_criteria or "The answer should be clear and accurate",
                            history
                        )
                    )
                    
                    # Update messages with new results
                    st.session_state.messages = results
                    
                    # Display the latest assistant response
                    if results:
                        last_assistant_msg = next(
                            (msg for msg in reversed(results) if msg["role"] == "assistant"),
                            None
                        )
                        if last_assistant_msg:
                            st.markdown(last_assistant_msg["content"])
                except Exception as e:
                    error_msg = f"I encountered an error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
                    logger.error(f"Error in chat: {e}", exc_info=True)
        
        st.rerun()


if __name__ == "__main__":
    main()
