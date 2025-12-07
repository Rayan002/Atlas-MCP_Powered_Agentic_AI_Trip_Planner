import streamlit as st
import asyncio
import os
import uuid
import sys
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_groq import ChatGroq
from loguru import logger
from datetime import datetime
from langfuse.langchain import CallbackHandler
import nest_asyncio

# Apply nest_asyncio to allow nested event loops in Streamlit
nest_asyncio.apply()

load_dotenv()

# --- 1. CONFIGURATION & LOGGING ---
st.set_page_config(
    page_title="Atlas | AI Trip Planner",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for rich UI
st.markdown("""
<style>
    .stChatMessage {
        border-radius: 10px;
        padding: 1rem;
    }
    .stChatMessage[data-testid="stChatMessageUser"] {
        background-color: #f0f2f6;
    }
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #FF4B4B;
        margin-bottom: 1rem;
    }
    .status-badge {
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .status-ok { background-color: #d4edda; color: #155724; }
    .status-err { background-color: #f8d7da; color: #721c24; }
</style>
""", unsafe_allow_html=True)

# Configure Logging (Adapted for Streamlit)
logger.remove()
logger.add(sys.stderr, level="INFO")

# MCP Configuration
MCP_SERVERS = {
    "wheather": {
        "transport": "streamable_http",
        "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp"),
    },
    "wishlist": {
         "transport": "streamable_http",
        "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8001/mcp"),
    },
    "airbnb": {
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@openbnb/mcp-server-airbnb", "--ignore-robots-txt"]
    },
    "Flight": {
        "transport": "streamable_http",
        "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8002/mcp"),
    },
    "Scout": {
        "transport": "streamable_http",
        "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8003/mcp"),
    },
}

# --- 2. AGENT CLASS (Refactored for Streamlit) ---

def get_sys_prompt():
    current_date = datetime.now().strftime("%Y-%m-%d")
    return f"""
# IDENTITY
You are **Atlas**, an elite AI Travel Planner.
Current Date: {current_date}

# YOUR TOOLBOX
1. **weather**: Check this FIRST.
2. **flights**: Establish anchors.
3. **airbnb**: Find accommodation.
4. **scout**: Hidden gems.

# PLANNING RULES
* **Step-by-Step:** Gather data first.
* **Tone:** Enthusiastic, knowledgeable. Use emojis (✈️, 🏨, 🍜).

# OUTPUT FORMAT
## 📅 [Trip Name]
**Budget Estimate:** [Total Cost]
### Day 1: ...
"""

class TripPlannerAgent:
    """Streamlit-compatible AI Trip Planner"""
    
    def __init__(self):
        self.mcp_client = None
        self.agent = None
        self.checkpointer = MemorySaver()
        self.langfuse_handler = None
        self.thread_id = f"trip-{uuid.uuid4().hex[:8]}"

    async def setup(self):
        """Initialize the agent"""
        logger.info("Initializing Atlas Agent...")
        
        # LLM Setup
        try:
            GROQ_API_KEY = os.getenv("GROQ_API_KEY")
            if not GROQ_API_KEY:
                raise ValueError("GROQ_API_KEY not found in environment variables")
                
            llm = ChatGroq(
                model="llama-3.1-8b-instant",
                temperature=0,
                api_key=GROQ_API_KEY
            )
        except Exception as e:
            logger.critical(f"LLM Error: {e}")
            raise e
        
        # MCP Connection
        try:
            self.mcp_client = MultiServerMCPClient(MCP_SERVERS)
            # We force a connection check here to fail early if servers are down
            # Note: MultiServerMCPClient connects lazily or on enter usually, 
            # so we let the agent handle tool retrieval.
        except Exception as e:
            logger.error(f"MCP Connection Error: {e}")
            raise e

        # Tools
        try:
            tools = await self.mcp_client.get_tools()
        except Exception as e:
            logger.error(f"Failed to load tools: {e}")
            raise e
            
        # Agent Creation
        self.agent = create_agent(
            model=llm,
            tools=tools,
            checkpointer=self.checkpointer,
            system_prompt=get_sys_prompt()
        )

        # Langfuse
        try:
            self.langfuse_handler = CallbackHandler()
        except Exception:
            self.langfuse_handler = None
            
        logger.success("Atlas Agent Ready")
        return True

    async def cleanup(self):
        if self.mcp_client:
            await self.mcp_client.cleanup()

    async def process_message(self, user_input):
        config = {"configurable": {"thread_id": self.thread_id}}
        callbacks = [self.langfuse_handler] if self.langfuse_handler else []
        if callbacks:
            config["callbacks"] = callbacks

        result = await self.agent.ainvoke(
            input={"messages": [{"role": "user", "content": user_input}]},
            config=config
        )
        
        # Extract response text
        try:
            response = result["messages"][-1].content
        except Exception:
            response = str(result)
        return response

# --- 3. SESSION STATE MANAGEMENT ---

if "messages" not in st.session_state:
    st.session_state.messages = []

if "agent_instance" not in st.session_state:
    st.session_state.agent_instance = None

if "agent_initialized" not in st.session_state:
    st.session_state.agent_initialized = False

# --- 4. ASYNC HELPERS (The Fix for Event Loop Closed) ---

async def init_agent():
    """Async initializer"""
    agent = TripPlannerAgent()
    await agent.setup()
    return agent

def get_agent():
    """
    Retrieves the agent. 
    If the event loop was closed (RuntimeError), it creates a new agent.
    """
    # If no agent exists, create one
    if st.session_state.agent_instance is None:
        try:
            st.session_state.agent_instance = asyncio.run(init_agent())
            st.session_state.agent_initialized = True
        except Exception as e:
            st.error(f"Failed to initialize agent: {e}")
            return None
            
    return st.session_state.agent_instance

async def run_chat(agent, user_input):
    """
    Runs the chat. If 'Event loop is closed' happens, 
    we catch it, allow the UI to re-trigger initialization.
    """
    try:
        response = await agent.process_message(user_input)
        return response
    except RuntimeError as e:
        if "Event loop is closed" in str(e):
            raise RuntimeError("LOOP_CLOSED")
        raise e

# --- 5. UI LAYOUT ---

# Sidebar
with st.sidebar:
    st.markdown("## ⚙️ Control Center")
    st.markdown(f"**Session ID:** `{st.session_state.get('agent_instance', {}).thread_id if st.session_state.agent_instance else 'Not Connected'}`")
    
    status_col1, status_col2 = st.columns(2)
    with status_col1:
        st.markdown("**System:**")
    with status_col2:
        if st.session_state.agent_initialized:
            st.markdown('<span class="status-badge status-ok">ONLINE</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="status-badge status-err">OFFLINE</span>', unsafe_allow_html=True)
            
    if st.button("🔄 Reset Agent", type="secondary"):
        st.session_state.agent_instance = None
        st.session_state.agent_initialized = False
        st.session_state.messages = []
        st.rerun()
        
    st.markdown("---")
    st.markdown("### 🛠️ Active Tools")
    st.code("\n".join(MCP_SERVERS.keys()), language="text")

# Main Page
st.markdown('<div class="main-header">🗺️ Atlas: AI Trip Planner</div>', unsafe_allow_html=True)
st.caption("Powered by Google Groq, MCP, and LangGraph")

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User Input
if prompt := st.chat_input("Where do you want to go?"):
    # 1. Add user message to state
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. Generate Response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("🤔 *Atlas is consulting the maps...*")
        
        try:
            # Get or Create Agent
            agent = get_agent()
            
            if agent:
                try:
                    # Execute Async Logic safely
                    full_response = asyncio.run(run_chat(agent, prompt))
                    
                    # Display Result
                    message_placeholder.markdown(full_response)
                    st.session_state.messages.append({"role": "assistant", "content": full_response})
                    
                except RuntimeError as e:
                    if str(e) == "LOOP_CLOSED":
                        # The Critical Fix:
                        # If the loop inside the cached agent is dead, we must kill the agent and restart.
                        message_placeholder.markdown("⚠️ *Connection lost (Event Loop Closed). Reconnecting protocols...*")
                        logger.warning("Event loop closed. Re-initializing agent...")
                        
                        # Force reset
                        st.session_state.agent_instance = None
                        
                        # Retry immediately with new agent
                        agent = get_agent() 
                        full_response = asyncio.run(run_chat(agent, prompt))
                        
                        message_placeholder.markdown(full_response)
                        st.session_state.messages.append({"role": "assistant", "content": full_response})
                    else:
                        raise e
                        
        except Exception as e:
            message_placeholder.error(f"❌ An error occurred: {str(e)}")
            logger.exception("Streamlit Chat Error")