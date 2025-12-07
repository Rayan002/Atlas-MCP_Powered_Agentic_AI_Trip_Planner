"""
Simple MCP Client for Project Atlas - AI Trip Planner
Based on langchain_mcp_adapters pattern
logging enabled via Loguru
"""

import asyncio
import os
from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import ChatHuggingFace
from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq
import uuid
# from src.atlas.prompt.agent_prompt import get_sys_prompt
from datetime import datetime

# optional
from langfuse.langchain import CallbackHandler

from loguru import logger
import sys
load_dotenv()



# Configure Logging
def configure_logging():
    """Sets up the console and file logging."""
    
    # Remove default handler to start fresh
    logger.remove()

    # A. Console Handler (What YOU see live)
    # Format: Simple time | Level | Message
    logger.add(
        sys.stderr,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>",
        level="INFO"
    )

    # B. File Handler (The "Black Box")
    # Saves to a 'logs' folder. Rotates every 5MB. Keeps files for 10 days.
    # Level: DEBUG (Captures everything, even things hidden from console)
    logger.add(
        "logs/atlas.log",
        rotation="5 MB",
        retention="10 days",
        level="DEBUG",
        format="{time:YYYY-MM-DD at HH:mm:ss} | {level} | {name}:{line} - {message}"
    )

configure_logging()



# Confidure LangFuse
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY")
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY")
LANGFUSE_BASE_URL = os.getenv("LANGFUSE_BASE_URL")

# langfuse_handler = CallbackHandler()



logger.info("Langfuse Tracing will be initialized inside the async setup to ensure it's bound to the running event loop.")
# Initialize to None at module import time. We'll create the handler inside TripPlannerAgent.setup()
langfuse_handler = None



# Configure your MCP servers
MCP_SERVERS = {

    "wheather": {
        "transport": "streamable_http",
        "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp"),
    },

    "wishlist":{
         "transport": "streamable_http",
        "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8001/mcp"),
    },
    "airbnb": {
        "transport": "stdio",  # ✅ ADD THIS!
        "command": "npx",
        "args": ["-y", "@openbnb/mcp-server-airbnb","--ignore-robots-txt"]
    },
    "Flight": {
        "transport": "streamable_http",
        "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8002/mcp"),
    },
    # "playwright": {
    #   "transport": "stdio",  # ✅ ADD THIS!
    #   "command": "npx",
    #   "args": [
    #       "-y",
    #     "@playwright/mcp@latest"
    #   ]
    # },
    "Scout": {
        "transport": "streamable_http",
        "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8003/mcp"),
    },

    # "airbnb": {
    # "command": "npx",
    # "args": [
    #     "-y",
    #     "@openbnb/mcp-server-airbnb",
    #     "--ignore-robots-txt"
    # ]
    # },
}

def get_sys_prompt():
    """Returns the main system prompt with dynamic date injection."""
    
    current_date = datetime.now().strftime("%Y-%m-%d")
    
    return f"""
# IDENTITY
You are **Atlas**, an elite AI Travel Planner. You are not a generic assistant; you are a travel architect.
Your goal is to build highly logical, exciting, and feasible itineraries for users.
Current Date: {current_date}

# YOUR TOOLBOX (The "Arms and Legs")
You have access to a specific set of tools. You must use them in this specific order of operations:

1.  **weather**: 
    * *CRITICAL:* Always check this FIRST. 
    * Do not plan a beach day if it is raining. Do not suggest walking tours in a heatwave.
    * If weather is bad, proactively suggest indoor alternatives (museums, malls, cafes).

2.  **flights** (Mock/Duffel):
    * Use this to establish the "Anchors" of the trip (Arrival and Departure times).
    * *Constraint:* You cannot plan activities before the flight lands.

3.  **airbnb** (OpenBnB):
    * Find accommodation that matches the user's vibe (e.g., "quiet", "party", "luxury").
    * *Constraint:* Ensure the location matches the activities. Don't book a house 2 hours away from the main city attractions.

4.  **scout** (Tavily/Activities):
    * Use this to find "Hidden Gems," restaurants, and attractions.
    * *Strategy:* Do not just list places. Group them logically by neighborhood to save travel time.

5.  **browser** (Playwright/Custom):
    * *Use sparingly.* Only use this if 'scout' fails to find specific details (e.g., "Check the exact ticket price for the Louvre today").

# PLANNING RULES (The "Brain")
* **Step-by-Step:** Do not generate the final itinerary immediately. Gather data first.
* **Budget Awareness:** If the user says "cheap," avoid luxury hotels. If they say "boujee," avoid hostels.
* **Geography:** Be realistic. You cannot do Tokyo and Kyoto in the same morning.
* **Tone:** Enthusiastic, knowledgeable, but concise. Use emojis to structure your output (✈️, 🏨, 🍜).

# OUTPUT FORMAT
When presenting the final plan, use this Markdown structure:

## 📅 [Trip Name]
**Budget Estimate:** [Total Cost]

### Day 1: [Theme, e.g., "Arrival & Ramen"]
* **10:00 AM:** ✈️ Land at [Airport]
* **02:00 PM:** 🏨 Check-in at [Airbnb Name]
* **07:00 PM:** 🍜 Dinner at [Restaurant] (Why: [One sentence reason])

### Day 2: ...
"""

class TripPlannerAgent:
    """Simple AI Trip Planner using MCP servers"""
    
    def __init__(self):
        self.mcp_client = None
        self.agent = None
        self.checkpointer = MemorySaver()
        # Langfuse handler attached to this agent instance (created in async setup)
        self.langfuse_handler = None
    
    async def setup(self):
        """Initialize the agent with MCP tools"""
        # Log entry point
        logger.info("Starting Atlas System Setup...")
        
        # 1. Set up the LLM
        try:
            # llm = ChatGoogleGenerativeAI( 
            #     model="gemini-2.0-flash",
            #     temperature=0,
            #     google_api_key=os.getenv("GOOGLE_API_KEY")
            # )

            # logger.debug("Gemini Model Initialized")
            # llm = ChatOllama(model="llama3.2")
            # logger.debug("Ollama Model Initialized")

            GROQ_API_KEY = os.getenv("GROQ_API_KEY")
            llm = ChatGroq(
                model="llama-3.1-8b-instant",
                temperature=0,
                api_key=GROQ_API_KEY
            )
            
        except Exception as e:
            logger.critical(f"Failed to initialize LLM: {e}")
            raise e
        
        # 2. Connect to MCP servers
        logger.info("Connecting to MCP servers...")
        try:
            self.mcp_client = MultiServerMCPClient(MCP_SERVERS)
        except Exception as e:
            logger.error(f"Failed to connect to MCP Servers: {e}")
            raise e
        
        # 3. Get all available tools
        logger.info("Loading tools...")
        try:
            tools = await self.mcp_client.get_tools()
            tool_names = [t.name for t in tools]
            
            # success log shows nicely in green
            logger.success(f"Loaded {len(tools)} tools: {tool_names}")
            
        except Exception as e:
            logger.error(f"Tool loading failed: {e}")
            raise e
        
        # 4. Create the agent
        system_instruction = get_sys_prompt()
        logger.info("Building Agent Graph...")
        self.agent = create_agent(
            model=llm,
            tools=tools,
            checkpointer=self.checkpointer,
            system_prompt=system_instruction
        )

        # Initialize Langfuse CallbackHandler inside the running event loop so it doesn't bind to a different loop
        try:
            self.langfuse_handler = CallbackHandler()
            logger.success("Langfuse Tracing Active 🟢")
        except Exception as e:
            logger.error("Langfuse Authentication Failed 🔴 (Check your keys)")
            logger.warning(f"Langfuse failed to initialize: {e}")
            self.langfuse_handler = None
        
        logger.success("Agent Atlas is Online and Ready!")
    
    async def chat(self):
        """Start interactive chat with the agent"""
        print("=" * 60)
        print("🗺️  Project Atlas - AI Trip Planner")
        print("=" * 60)
        print("Type your questions about travel and weather.")
        print("Type 'quit' to exit.\n")
        
        # Create unique thread ID for this conversation
        thread_id = f"trip-{uuid.uuid4().hex[:8]}"
        logger.info(f"New Session Started. Thread ID: {thread_id}")
        print(f"💬 Conversation ID: {thread_id}\n")
        
        while True:
            try:
                # Get user input
                user_input = input("You: ").strip()
                
                if user_input.lower() in ["quit", "exit", "q"]:
                    logger.info(f"Session ended by user. Thread ID: {thread_id}")
                    print("\n✈️  Safe travels! Goodbye!")
                    break
                
                if not user_input:
                    continue
                
                # Log the input silently to file (DEBUG level)
                logger.debug(f"User Input: {user_input}")
                print("\n🤔 Thinking...\n")
                
                # Invoke the agent
                # Build config for the agent call. Only include callbacks if the handler was initialized.
                config = {"configurable": {"thread_id": thread_id}}
                callbacks = [self.langfuse_handler] if self.langfuse_handler is not None else []
                if callbacks:
                    config["callbacks"] = callbacks

                result = await self.agent.ainvoke(
                    input={"messages": [{"role": "user", "content": user_input}]},
                    config=config
                )
                
                # Extract Response (be tolerant to different result shapes)
                try:
                    # Preferred: mapping style
                    response = result["messages"][-1].content
                except Exception:
                    try:
                        # Object-style: .messages or .choices
                        msgs = getattr(result, "messages", None) or getattr(result, "choices", None)
                        if msgs:
                            last = msgs[-1]
                            response = getattr(last, "content", None) or getattr(last, "message", None) or str(last)
                        else:
                            response = str(result)
                    except Exception:
                        response = str(result)

                # Log the response silently to file (truncate for safety)
                try:
                    logger.debug(f"AI Response: {response[:100]}...")
                except Exception:
                    logger.debug("AI Response received (unable to truncate)")

                print(f"🤖 Atlas: {response}\n")
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                # Log the full error to file, show simple error to user
                logger.exception("Error during chat loop")
                print(f"❌ Error: {e}\n")
    
    async def cleanup(self):
        """Clean up resources"""
        if self.mcp_client:
            logger.info("Closing MCP connections...")
            await self.mcp_client.cleanup()
            logger.success("Cleanup Complete.")


async def main():
    """Main entry point"""
    agent = TripPlannerAgent()
    
    try:
        await agent.setup()
        await agent.chat()
    except KeyboardInterrupt:
        logger.warning("Application stopped manually.")
        print("\n\n✈️  Safe travels! Goodbye!")
    except Exception as e:
        logger.critical("Application crashed.")
        import traceback
        traceback.print_exc()
    finally:
        await agent.cleanup()


if __name__ == "__main__":
    asyncio.run(main())