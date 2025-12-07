# from fastmcp import FastMCP
# from fast_flights import FlightData, Passengers, get_flights
# # for information about the fast_flight refer the git repo
# # https://github.com/salamentic/google-flights-mcp?tab=readme-ov-file#flight-planner-mcp-server


# # Initialize the FastMCP server
# mcp = FastMCP("Atlas Flights")

# @mcp.tool()
# def search_flights(origin: str, destination: str, date: str) -> str:
#     """
#     Search for one-way flights using Google Flights data.
    
#     Args:
#         origin: Airport code (e.g., "JFK", "LHR")
#         destination: Airport code (e.g., "TYO", "CDG")
#         date: Date in YYYY-MM-DD format (e.g., "2025-06-01")
#     """
#     try:
#         # Create the flight data object required by fast_flights
#         flight_dt = FlightData(date=date, from_airport=origin, to_airport=destination)
        
#         # Configure passengers (default to 1 adult for simplicity)
#         passengers = Passengers(adults=1, children=0, infants_in_seat=0, infants_on_lap=0)
        
#         # specific query to fast_flights
#         result = get_flights(
#             flight_data=[flight_dt],
#             trip="one-way",
#             seat="economy",
#             passengers=passengers,
#             fetch_mode="fallback", # safely tries multiple methods
#         )
        
#         # Format the output into a readable string
#         output = f"Found flights from {origin} to {destination} on {date}:\n"
#         output += f"Current Low Price: {result.current_price}\n"
        
#         # List top 3 flights found
#         for i, flight in enumerate(result.flights[:3]):
#             output += f"\nFlight {i+1}: {flight.name}"
#             output += f"\n  Departure: {flight.departure} ({flight.departure_time})"
#             output += f"\n  Arrival: {flight.arrival} ({flight.arrival_time})"
#             output += f"\n  Duration: {flight.duration}"
            
#         return output

#     except Exception as e:
#         return f"Error searching flights: {str(e)}"

# if __name__ == "__main__":
#     mcp.run(transport="streamable-http",port = 8002)



import os
import requests
from fastmcp import FastMCP
from dotenv import load_dotenv

# 1. Load environment variables
load_dotenv()
DUFFEL_TOKEN = os.getenv("DUFFEL_API_KEY")

if not DUFFEL_TOKEN:
    raise ValueError("Missing DUFFEL_API_TOKEN in .env file")

# 2. Define API Constants
API_URL = "https://api.duffel.com/air/offer_requests"
HEADERS = {
    "Authorization": f"Bearer {DUFFEL_TOKEN}",
    "Duffel-Version": "v2",  # <--- This fixes your error
    "Content-Type": "application/json",
    "Accept-Encoding": "gzip"
}

mcp = FastMCP("Atlas Flights")

@mcp.tool()
def search_one_way_flights(origin: str, destination: str, date: str) -> str:
    """
    Search for one-way flights using Duffel API (Raw HTTP version).
    
    Args:
        origin: 3-letter Airport code (e.g. "LHR")
        destination: 3-letter Airport code (e.g. "JFK")
        date: Date in YYYY-MM-DD format
    """
    try:
        print(f"Searching Duffel (v2): {origin} -> {destination} on {date}")
        
        # 1. Construct the payload
        payload = {
            "data": {
                "slices": [
                    {
                        "origin": origin,
                        "destination": destination,
                        "departure_date": date
                    }
                ],
                "passengers": [{"type": "adult"}],
                "cabin_class": "economy"
            }
        }

        # 2. Send the Request
        response = requests.post(API_URL, headers=HEADERS, json=payload)
        
        # 3. Handle Errors
        if response.status_code != 201:
            error_data = response.json()
            return f"API Error {response.status_code}: {error_data.get('errors', [{}])[0].get('message', 'Unknown error')}"

        data = response.json()["data"]
        offers = data.get("offers", [])

        # 4. Format Output
        results = []
        # Limit to top 5 cheapest options
        sorted_offers = sorted(offers, key=lambda x: float(x["total_amount"]))[:5]

        for offer in sorted_offers:
            airline = offer["owner"]["name"]
            amount = offer["total_amount"]
            currency = offer["total_currency"]
            
            # Get flight details from the first segment
            slice_data = offer["slices"][0]
            segment = slice_data["segments"][0]
            
            dep_time = segment["departing_at"]
            arr_time = segment["arriving_at"]
            duration = slice_data["duration"]

            results.append(
                f"- {airline}: {amount} {currency} | {dep_time} -> {arr_time} ({duration})"
            )

        if not results:
            return "No flights found."

        return "\n".join(results)

    except Exception as e:
        return f"System Error: {str(e)}"

if __name__ == "__main__":
    mcp.run(transport="streamable-http",port=8002)