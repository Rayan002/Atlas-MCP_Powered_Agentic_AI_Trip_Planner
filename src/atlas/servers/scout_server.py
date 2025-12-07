import os
from fastmcp import FastMCP
from tavily import TavilyClient
from dotenv import load_dotenv

# 1. Load Keys
load_dotenv()
TAVILY_KEY = os.getenv("TAVILY_API_KEY")

# 2. Initialize Server & Client
mcp = FastMCP("Atlas Activities")

if TAVILY_KEY:
    tavily = TavilyClient(api_key=TAVILY_KEY)
    print("🚀 Tavily Search Mode: ENABLED")
else:
    tavily = None
    print("⚠️ Tavily Key missing. Using Mock Mode.")

@mcp.tool()
def find_places_to_visit(location: str, interest: str = "tourist attractions") -> str:
    """
    Finds highly rated places, hidden gems, or events using AI-optimized search.
    
    Args:
        location: City or region (e.g. "Kyoto", "Brooklyn")
        interest: What to look for (e.g. "ramen shops", "museums", "hiking trails")
    """
    if not tavily:
        return _mock_search(location, interest)

    try:
        print(f"🔍 Tavily searching: {interest} in {location}")
        
        # This one line does the magic:
        # - search_depth="advanced": Digs deeper than a normal search
        # - include_answer=True: Asks Tavily to write a summary for us
        response = tavily.search(
            query=f"best {interest} in {location} with reviews and prices",
            search_depth="advanced",
            include_answer=True,
            max_results=5
        )
        
        # 1. The "Direct Answer" (High value, low tokens)
        output = f"💡 AI Summary: {response.get('answer', 'No summary available.')}\n\n"
        output += "--- Top Recommendations ---\n"

        # 2. The Cleaned Results
        for result in response.get('results', []):
            title = result.get('title')
            url = result.get('url')
            # Tavily gives us 'content' which is already cleaned text!
            content = result.get('content')[:300] # Limit to 300 chars
            
            output += f"📍 {title}\n"
            output += f"   🔗 {url}\n"
            output += f"   📝 {content}...\n\n"

        return output

    except Exception as e:
        return f"Tavily Error: {str(e)}"

# --- Mock Fallback (Keep this for when you run out of free credits) ---
def _mock_search(location, interest):
    return f"[MOCK] Found amazing {interest} in {location}: 1. Central {location} Spot, 2. Old Town {interest}."

if __name__ == "__main__":
    mcp.run(transport="streamable-http",port=8003)