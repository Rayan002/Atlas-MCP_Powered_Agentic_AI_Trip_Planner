# 🗺️ Project Atlas - AI Trip Planner

An AI-powered travel planner using LangChain, LangGraph, and Google Gemini. Orchestrates MCP servers for flights (Duffel), weather (OpenMeteo), activities (Tavily), accommodations (OpenBnB), and wishlists.

---

## 🎯 Overview

**Atlas** is an AI-powered travel companion that transforms how users plan trips. Instead of juggling multiple websites, users simply describe their travel needs in natural language. Atlas:

- 🌤️ **Checks weather** at destinations (OpenMeteo API)
- ✈️ **Searches flights** in real-time (Duffel API v2)
- 🏨 **Finds accommodations** with style matching (OpenBnB MCP - an AirBnB MCP Server)
- 🎭 **Discovers activities** and hidden gems (Tavily AI Search)
- 📋 **Manages wishlists** for trip planning
- 📊 **Provides cost estimates** and itinerary recommendations

---

## 🏗️ Architecture

### High-Level Diagram

```
┌─────────────────────────────────────────────────────────┐
│                    User Interfaces                      │
│  ┌──────────────┐          ┌──────────────┐             │
│  │ CLI Client   │          │ Streamlit UI │             │
│  │ (async)      │          │ (web)        │             │
│  └──────────────┘          └──────────────┘             │
└───────────────┬──────────────────────────┬──────────────┘
                │                          │
                └──────────────┬───────────┘
                               │
        ┌──────────────────────▼─────────────────────────┐
        │         LangGraph Agent Executor               │
        │  (Orchestrates tools, manages chat state)      │
        │                                                │
        └──────────────────────┬─────────────────────────┘
                               │
        ┌──────────────────────▼─────────────────────────┐
        │       MultiServerMCPClient (langchain)         │
        │     (Routes requests to specialized servers)   │
        └──────┬───┬───┬───┬─────────────────────────────┘
               │   │   │   │
     ┌─────────┘   │   │   └─────────────────┐
     │             │   │                     │
┌────▼────┐  ┌────▼────┐  ┌────▼────┐  ┌────▼────┐  ┌────▼────┐
│ Flight  │  │ Weather │  │ Scout   │  │Wishlist │  │ Airbnb  │
│ Server  │  │ Server  │  │ Server  │  │ Server  │  │ Server  │
│Port 8002│  │Port 8000│  │Port 8003│  │Port 8001│  │ (npx)   │
└────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘
     │            │            │            │            │
┌────▼────────────▼────────────▼────────────▼────────────▼────┐
│             External APIs & Services                        │
│  Duffel (Flights) │ OpenMeteo │ Tavily  │ OpenBnB │         |
└─────────────────────────────────────────────────────────────┘
```

### Technology Stack

| Layer             | Technology                               | Purpose                              |
| ----------------- | ---------------------------------------- | ------------------------------------ |
| **LLM**           | Google Gemini 2.5 Flash / Groq Llama 3.1 | Core reasoning engine                |
| **Orchestration** | LangChain + LangGraph                    | Agent loop & tool routing            |
| **MCP Servers**   | FastMCP                                  | Tool protocol standardization        |
| **Async Runtime** | asyncio                                  | Event loop management                |
| **Logging**       | Loguru                                   | Structured logging to console + file |
| **Tracing**       | Langfuse (optional)                      | Observability & debugging            |
| **Web UI**        | Streamlit                                | Interactive chat interface           |
| **CLI**           | Built-in async                           | Terminal-based chat                  |
| **Config**        | python-dotenv                            | Environment management               |

---

## 🚀 Quick Start

### 1. Install & Setup

```bash
python -m venv venv
source venv/Scripts/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

Create `.env` in project root:

```bash
# LLM (pick one)
GOOGLE_API_KEY=your_gemini_key
GROQ_API_KEY=your_groq_key

# APIs
DUFFEL_API_KEY=your_duffel_key
TAVILY_API_KEY=your_tavily_key

# Optional
LANGFUSE_SECRET_KEY=your_secret_key
LANGFUSE_PUBLIC_KEY=your_public_key
```

### 3. Start MCP Servers

Open **4 separate terminals**:

```bash
python -m src.atlas.servers.flight_server      # Port 8002 - Flight search
python -m src.atlas.servers.wish_list_server   # Port 8001 - Wishlist management
python -m src.atlas.servers.wheather_server    # Port 8000 - Weather forecasts
python -m src.atlas.servers.scout_server       # Port 8003 - Activities discovery
```

Or if you have root wrapper scripts:

```bash
python flight_server.py
python wish_list_server.py
python wheather_server.py
python scout_server.py
```

### 4. Run the Application

**CLI Mode** (Recommended):

```bash
python -m src.atlas.client.client
```

**Web UI** (Streamlit):

```bash
streamlit run src/atlas/client/app.py
# Opens at http://localhost:8501
```

---

## 📁 Project Structure

```
project atlas/
├── README.md                          # Documentation (this file)
├── requirements.txt                   # Python dependencies
├── .env                              # API keys & config (not tracked)
├── test.py                           # Test script
│
├── src/atlas/                        # Main application package
│   ├── __init__.py
│   │
│   ├── client/                       # User Interface Layer
│   │   ├── client.py                 # CLI agent (async, async main loop)
│   │   └── app.py                    # Streamlit web UI interface
│   │
│   ├── servers/                      # MCP Tool Servers (FastMCP)
│   │   ├── flight_server.py          # ✈️ Flight search (Duffel API, Port 8002)
│   │   ├── wheather_server.py        # 🌤️ Weather forecasts (OpenMeteo, Port 8000)
│   │   ├── scout_server.py           # 🎭 Activities discovery (Tavily, Port 8003)
│   │   └── wish_list_server.py       # 📋 Wishlist management (In-memory, Port 8001)
│   │
│   ├── prompt/                       # Prompt Templates
│   │   └── agent_prompt.py           # System instructions & planning rules
│   │
│   │
│   └── config/                       # Configuration (empty - for future use)
│       └── env loader
│
├── tests/                            # Test suite directory (if created)
│
├── logs/                             # Application logs (auto-created)
│   └── atlas.log                     # Rotating log file (5MB, 10-day retention)
│
└── __pycache__/                      # Python cache (ignored in git)
```

### Key Files

| File                                    | Purpose                                         | Status    |
| --------------------------------------- | ----------------------------------------------- | --------- |
| `src/atlas/client/client.py`            | CLI agent with async MCP orchestration          | ✅ Active |
| `src/atlas/client/app.py`               | Streamlit web interface with session management | ✅ Active |
| `src/atlas/servers/flight_server.py`    | MCP server for flight searches (Duffel)         | ✅ Active |
| `src/atlas/servers/wheather_server.py`  | MCP server for weather/forecasts (OpenMeteo)    | ✅ Active |
| `src/atlas/servers/scout_server.py`     | MCP server for activities discovery (Tavily)    | ✅ Active |
| `src/atlas/servers/wish_list_server.py` | MCP server for wishlist management              | ✅ Active |
| `src/atlas/prompt/agent_prompt.py`      | System prompt with planning instructions        | ✅ Active |

---

## ⚙️ MCP Servers

| Server       | Port  | Purpose                | API       |
| ------------ | ----- | ---------------------- | --------- |
| **Flight**   | 8002  | Search flights         | Duffel v2 |
| **Weather**  | 8000  | Check forecasts        | OpenMeteo |
| **Scout**    | 8003  | Find activities/places | Tavily    |
| **Wishlist** | 8001  | Manage destinations    | In-memory |
| **Airbnb**   | (npx) | Find accommodations    | OpenBnB   |

---

## � API Setup

### Google Gemini

1. Visit [Google AI Studio](https://aistudio.google.com)
2. Create API key → add to `.env` as `GOOGLE_API_KEY`

**Alternative:** [Groq Llama 3.1](https://console.groq.com) (faster) → `GROQ_API_KEY`

### Duffel (Flights)

1. Sign up at [Duffel](https://duffel.com)
2. Get test/prod API key → `DUFFEL_API_KEY`

### Tavily (Activities)

1. Sign up at [Tavily](https://tavily.com)
2. Get API key → `TAVILY_API_KEY`

### OpenMeteo (Weather)

✅ **Free, no API key required!**

### Langfuse (Optional)

1. Sign up at [Langfuse](https://langfuse.com)
2. Create project, add keys to `.env` for tracing

---

## �️ Development

### Adding a New Server

1. Create `src/atlas/servers/my_server.py`:

```python
from fastmcp import FastMCP

mcp = FastMCP("My Server")

@mcp.tool()
def my_tool(param: str) -> str:
    return f"Result: {param}"

if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8004)
```

2. Create root wrapper `my_server.py`:

```python
import sys
sys.path.insert(0, "src")
from atlas.servers.my_server import mcp
if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8004)
```

3. Register in `MCP_SERVERS` dict (client.py / app.py):

```python
MCP_SERVERS = {
    "my_server": {
        "transport": "streamable_http",
        "url": "http://127.0.0.1:8004/mcp",
    }
}
```

---

## 🐛 Troubleshooting

| Issue                                              | Solution                                          |
| -------------------------------------------------- | ------------------------------------------------- |
| **"Connection refused: 127.0.0.1:8000"**           | Start all 4 MCP servers in separate terminals     |
| **"DUFFEL_API_KEY not found"**                     | Create `.env` file with your API keys             |
| **"Task got Future attached to a different loop"** | ✅ Already fixed—handler created inside `setup()` |
| **Slow responses**                                 | Use Groq Llama instead of Gemini (faster)         |
| **Event loop already running (Streamlit)**         | ✅ Handled via `nest_asyncio.apply()`             |
| **No logs showing**                                | Check `logs/atlas.log` file                       |

---

## 📚 Key Features

✅ **Multi-turn conversations** with state persistence (LangGraph MemorySaver)  
✅ **Async I/O** for fast API calls  
✅ **Centralized logging** (Loguru → console + rotating files)  
✅ **Graceful API fallbacks** (e.g., mock search if Tavily fails)  
✅ **Type hints** throughout (Pydantic models)  
✅ **Optional observability** (Langfuse tracing)

---

## � Resources

- [LangChain Docs](https://python.langchain.com)
- [LangGraph Docs](https://langchain-ai.github.io/langgraph)
- [FastMCP Docs](https://modelcontextprotocol.io)
- [Loguru Docs](https://loguru.readthedocs.io)

---

**Happy travels! ✈️🗺️**

Last Updated: December 2025 | Version: 1.0.0
