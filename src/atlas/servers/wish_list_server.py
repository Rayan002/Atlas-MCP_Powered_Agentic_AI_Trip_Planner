# """
# Docstring for wish_list_server - Build with fastmcp
# Provides wishlist information tools for the AI Trip Planner
# Get and store or Provide information about the wish list 
# """

# from fastmcp import FastMCP
# from datetime import datetime
# from typing import Optional

# mcp = FastMCP("Wish List Server")

# wish_list_db ={}
# wish_list_id = 1000

# def get_current_date():
#     """
#     Docstring for get_current_date
#     returns current date in YYYY-MM-DD
#     """

#     return datetime.now().strftime("%Y-%m-%d")


# @mcp.tool()
# def add_to_wishlist(city: str,priority:Optional[str]=None,notes:Optional[str] = None):
#     """
#     Docstring for add_to_wishlist
    
#     :param city: Description
#     :type city: str
#     :param priority: Description
#     :type priority: Optional[str]
#     :param notes: Description
#     :type notes: Optional[str]

#     Add the details to the wish list db and store
#     """

#     global wish_list_id
#     wish_list_id += 1  # Increment and save
#     id = wish_list_id

#     wish_list_db[city] = {
#         "id":id,
#         "added_date":get_current_date(),
#         "city":city,
#         "priority":priority,
#         "notes":notes
#     }

    

#     return {
#         "result":True,
#         "message":f"{city} added to wish list successfully with wish list id: {id} ",
#         "wish list": wish_list_db
#     }


# @mcp.tool()
# def get_wishlist(city:Optional[str]=None):
#     """
#     Docstring for get_wishlist
    
#     :param city: Description
#     :type city: Optional[str]

#     get the details by name of the city

#     Return the full wish list 
#     or
#     Return the wish list by city name
#     """

#     if city:
#         list =  wish_list_db.get(city)

#         if list is None:
#              return f"'{city}' is not in your wishlist."
        
#         return {
#         "result":True,
#         "message":f"You plan for {city} ",
#         "wish list": list
#     }

#     if not wish_list_db:
#         return "Your wishlist is empty. Add some destinations!"

#     return {
#         "result":True,
#         "message":f"Wish List: ",
#         "wish list": wish_list_db
#     }

# @mcp.tool()
# def remove_from_wishlist(city:str):
#     """
#     Docstring for remove_from_wishlist
    
#     :param city: Description
#     :type city: str

#     remove the city from the database
#     """
#     if wish_list_db.get(city):
#         pop_city = wish_list_db.pop(city)
#         return {
#         "result":True,
#         "message":f"operation success ",
#         "removed city": pop_city
#         }
    
#     return {
#         "result":True,
#         "message":f"operation failed, no city found:{city} ",
#         "removed city": None
#         }





# if __name__ == "__main__":
#     mcp.run(transport="streamable-http")
    


# ====================================================================================================================
# VERSION - 02 CODE
# =====================================================================================================================



# """
# Docstring for wish_list_server - Build with fastmcp
# Provides wishlist information tools for the AI Trip Planner
# Get and store or Provide information about the wish list 
# """
# from fastmcp import FastMCP
# from datetime import datetime
# from typing import Optional, Dict
# from pydantic import BaseModel, Field
# from enum import Enum

# mcp = FastMCP("Wish List Server")

# # Pydantic Models
# class PriorityLevel(str, Enum):
#     """Priority levels for wishlist items"""
#     HIGH = "high"
#     MEDIUM = "medium"
#     LOW = "low"

# class WishlistItem(BaseModel):
#     """Model for a single wishlist item"""
#     id: int = Field(..., description="Unique identifier for the wishlist item")
#     added_date: str = Field(..., description="Date when item was added (YYYY-MM-DD)")
#     city: str = Field(..., description="Name of the city")
#     priority: PriorityLevel = Field(default=PriorityLevel.MEDIUM, description="Priority level")
#     notes: Optional[str] = Field(default="", description="User notes about the destination")

# class WishlistResponse(BaseModel):
#     """Standard response model"""
#     result: bool = Field(..., description="Whether the operation succeeded")
#     message: str = Field(..., description="Human-readable message")
#     data: Optional[Dict] = Field(default=None, description="Response data")

# # Database
# wish_list_db: Dict[str, WishlistItem] = {}
# wish_list_id = 1000

# def get_current_date() -> str:
#     """
#     Get current date in YYYY-MM-DD format
    
#     Returns:
#         Current date as string
#     """
#     return datetime.now().strftime("%Y-%m-%d")

# @mcp.tool()
# def add_to_wishlist(
#     city: str,
#     priority: Optional[str] = "medium",
#     notes: Optional[str] = ""
# ) -> str:
#     """
#     Add a city to your travel wishlist
    
#     Args:
#         city: Name of the city to add to wishlist
#         priority: Priority level (high/medium/low), defaults to medium
#         notes: Optional notes about why you want to visit
    
#     Returns:
#         Confirmation message with wishlist details
#     """
#     global wish_list_id
    
#     # Check if city already exists
#     if city in wish_list_db:
#         return f"❌ {city} is already in your wishlist!"
    
#     # Validate priority
#     try:
#         priority_enum = PriorityLevel(priority.lower() if priority else "medium")
#     except ValueError:
#         return f"❌ Invalid priority '{priority}'. Use: high, medium, or low"
    
#     # Increment ID
#     wish_list_id += 1
    
#     # Create Pydantic model
#     wishlist_item = WishlistItem(
#         id=wish_list_id,
#         added_date=get_current_date(),
#         city=city,
#         priority=priority_enum,
#         notes=notes or ""
#     )
    
#     # Store in database
#     wish_list_db[city] = wishlist_item
    
#     return f"""✅ {city} added to wishlist successfully!

# 📋 Details:
#    ID: {wishlist_item.id}
#    Priority: {wishlist_item.priority.value.upper()}
#    Added: {wishlist_item.added_date}
#    Notes: {wishlist_item.notes if wishlist_item.notes else 'None'}
# """

# @mcp.tool()
# def get_wishlist(city: Optional[str] = None) -> str:
#     """
#     Get wishlist details for a specific city or entire wishlist
    
#     Args:
#         city: Optional city name. If not provided, returns entire wishlist
    
#     Returns:
#         Formatted wishlist information
#     """
#     # Get specific city
#     if city:
#         wishlist_item = wish_list_db.get(city)
#         if wishlist_item is None:
#             return f"❌ '{city}' is not in your wishlist."
        
#         return f"""✅ Wishlist Details for {city}:

# 📋 ID: {wishlist_item.id}
# 📅 Added: {wishlist_item.added_date}
# ⭐ Priority: {wishlist_item.priority.value.upper()}
# 📝 Notes: {wishlist_item.notes if wishlist_item.notes else 'None'}
# """
    
#     # Get entire wishlist
#     if not wish_list_db:
#         return "📋 Your wishlist is empty. Add some destinations!"
    
#     result = f"📋 Your Travel Wishlist ({len(wish_list_db)} destinations):\n\n"
    
#     # Sort by priority (high -> medium -> low)
#     priority_order = {PriorityLevel.HIGH: 1, PriorityLevel.MEDIUM: 2, PriorityLevel.LOW: 3}
#     sorted_items = sorted(
#         wish_list_db.items(),
#         key=lambda x: priority_order[x[1].priority]
#     )
    
#     for city_name, item in sorted_items:
#         result += f"""🌍 {city_name} (ID: {item.id})
#    Priority: {item.priority.value.upper()}
#    Added: {item.added_date}
#    Notes: {item.notes if item.notes else 'None'}

# """
    
#     return result

# @mcp.tool()
# def remove_from_wishlist(city: str) -> str:
#     """
#     Remove a city from your wishlist
    
#     Args:
#         city: Name of the city to remove
    
#     Returns:
#         Confirmation message
#     """
#     if city in wish_list_db:
#         removed_item = wish_list_db.pop(city)
#         return f"""✅ Removed {city} from your wishlist!

# Removed details:
#    ID: {removed_item.id}
#    Priority: {removed_item.priority.value.upper()}
#    Notes: {removed_item.notes if removed_item.notes else 'None'}
# """
    
#     return f"❌ '{city}' not found in your wishlist."

# @mcp.tool()
# def update_wishlist(
#     city: str,
#     priority: Optional[str] = None,
#     notes: Optional[str] = None
# ) -> str:
#     """
#     Update an existing wishlist item
    
#     Args:
#         city: Name of the city to update
#         priority: New priority level (high/medium/low)
#         notes: New notes
    
#     Returns:
#         Confirmation message
#     """
#     if city not in wish_list_db:
#         return f"❌ '{city}' not found in your wishlist."
    
#     wishlist_item = wish_list_db[city]
    
#     # Update priority if provided
#     if priority:
#         try:
#             wishlist_item.priority = PriorityLevel(priority.lower())
#         except ValueError:
#             return f"❌ Invalid priority '{priority}'. Use: high, medium, or low"
    
#     # Update notes if provided
#     if notes is not None:
#         wishlist_item.notes = notes
    
#     return f"""✅ Updated {city} in your wishlist!

# 📋 Updated Details:
#    ID: {wishlist_item.id}
#    Priority: {wishlist_item.priority.value.upper()}
#    Added: {wishlist_item.added_date}
#    Notes: {wishlist_item.notes if wishlist_item.notes else 'None'}
# """

# if __name__ == "__main__":
#     mcp.run(transport="streamable-http",port = 8001)





# =====================================================================================================
# VERSION -03 CODE
# =====================================================================================================

"""
Docstring for wish_list_server - Build with fastmcp
Provides wishlist information tools for the AI Trip Planner
"""
from fastmcp import FastMCP, Context
from datetime import datetime
from typing import Optional, Dict
from pydantic import BaseModel, Field
from enum import Enum
import json

# Initialize Server
mcp = FastMCP("Wish List Server")

# --- DATA MODELS ---
class PriorityLevel(str, Enum):
    """Priority levels for wishlist items"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class WishlistItem(BaseModel):
    """Model for a single wishlist item"""
    id: int = Field(..., description="Unique identifier")
    added_date: str = Field(..., description="Date added (YYYY-MM-DD)")
    city: str = Field(..., description="Name of the city")
    priority: PriorityLevel = Field(default=PriorityLevel.MEDIUM)
    notes: Optional[str] = Field(default="")

# --- DATABASE (In-Memory) ---
wish_list_db: Dict[str, WishlistItem] = {}
wish_list_id = 1000

# Helper
def get_current_date() -> str:
    return datetime.now().strftime("%Y-%m-%d")


# ==========================================
# 1. ✅ NEW: RESOURCES (Read-Only Data)
# ==========================================

@mcp.resource("wishlist://all")
def get_full_wishlist_resource() -> str:
    """
    Exposes the entire wishlist as a JSON 'file'.
    The AI can read this to understand the user's preferences in one go.
    """
    # Convert all Pydantic items to a list of dicts
    data = [item.model_dump() for item in wish_list_db.values()]
    return json.dumps(data, indent=2)

@mcp.resource("wishlist://{city}")
def get_city_resource(city: str) -> str:
    """
    Exposes a specific city's details as a resource.
    Example URI: wishlist://Tokyo
    """
    item = wish_list_db.get(city)
    if not item:
        return f"Error: {city} not found in wishlist."
    return item.model_dump_json(indent=2)


# ==========================================
# 2. TOOLS (Actions)
# ==========================================

@mcp.tool()
def add_to_wishlist(
    city: str,
    priority: Optional[str] = "medium",
    notes: Optional[str] = ""
) -> str:
    """Add a city to your travel wishlist"""
    global wish_list_id
    
    if city in wish_list_db:
        return f"❌ {city} is already in your wishlist!"
    
    try:
        priority_enum = PriorityLevel(priority.lower() if priority else "medium")
    except ValueError:
        return f"❌ Invalid priority '{priority}'"
    
    wish_list_id += 1
    
    wishlist_item = WishlistItem(
        id=wish_list_id,
        added_date=get_current_date(),
        city=city,
        priority=priority_enum,
        notes=notes or ""
    )
    
    wish_list_db[city] = wishlist_item
    
    # Notify the interface that the resource has changed!
    # (This tells the AI to re-read wishlist://all if it was caching it)
    # ctx.info(f"Wishlist updated: {city}") 
    
    return f"✅ {city} added (Priority: {priority_enum.value})"

@mcp.tool()
def get_wishlist(city: Optional[str] = None) -> str:
    """Get wishlist details (Tool version)"""
    if city:
        item = wish_list_db.get(city)
        if not item: return f"❌ '{city}' not found."
        return str(item.model_dump())
    
    if not wish_list_db:
        return "Wishlist is empty."
        
    return "\n".join([f"- {name} ({item.priority.value})" for name, item in wish_list_db.items()])

@mcp.tool()
def remove_from_wishlist(city: str) -> str:
    """Remove a city"""
    if city in wish_list_db:
        wish_list_db.pop(city)
        return f"✅ Removed {city}"
    return f"❌ '{city}' not found."

@mcp.tool()
def update_wishlist(city: str, priority: Optional[str] = None, notes: Optional[str] = None) -> str:
    """Update an item"""
    if city not in wish_list_db:
        return f"❌ '{city}' not found."
    
    item = wish_list_db[city]
    if priority:
        try:
            item.priority = PriorityLevel(priority.lower())
        except ValueError: return "Invalid priority"
    if notes is not None:
        item.notes = notes
        
    return f"✅ Updated {city}"


# ==========================================
# 3. ✅ NEW: PROMPTS (Templates)
# ==========================================

@mcp.prompt()
def plan_trip_from_wishlist(city_name: str) -> list:
    """
    A template to help the user ask for an itinerary based on a wishlist item.
    Selection of this prompt in the UI triggers this logic.
    """
    item = wish_list_db.get(city_name)
    
    # If the city is in our DB, we inject the notes into the prompt automatically
    context_notes = f" (Notes: {item.notes})" if item and item.notes else ""
    priority_info = f" It is a {item.priority.value} priority trip." if item else ""
    
    return [
        {
            "role": "user",
            "content": f"I want to plan a trip to {city_name}.{priority_info}{context_notes} Can you please check the weather and flights for next month?"
        }
    ]

@mcp.prompt()
def review_wishlist() -> list:
    """
    A template to ask the AI to analyze the full wishlist.
    """
    return [
        {
            "role": "user",
            "content": "Please look at my 'wishlist://all' resource. Group my destinations by continent and suggest which one is best to visit in June based on weather."
        }
    ]


if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8001)