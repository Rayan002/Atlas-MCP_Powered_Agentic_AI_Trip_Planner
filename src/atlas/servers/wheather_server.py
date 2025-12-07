"""
Weather MCP Server - Built with FastMCP
Provides weather information tools for the AI Trip Planner
"""
from rich import print
from fastmcp import FastMCP
import httpx
from datetime import datetime
from typing import Optional

# Initialize FastMCP server
mcp = FastMCP("Weather Server")

# Free weather API - OpenMeteo (no API key required)
BASE_URL = "https://api.open-meteo.com/v1"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1"


async def get_coordinates(city: str) -> Optional[dict]:
    """Get latitude and longitude for a city."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{GEOCODING_URL}/search",
                params={"name": city, "count": 1, "language": "en", "format": "json"}
            )
            response.raise_for_status()
            print(f"raise for status: {response.raise_for_status}")
            data = response.json()
            print(f"response data: {response.json()}")
            
            if data.get("results"):
                result = data["results"][0]
                print(result)
                return {
                    "latitude": result["latitude"],
                    "longitude": result["longitude"],
                    "name": result["name"],
                    "country": result.get("country", "Unknown")
                }
            return None
        except Exception as e:
            print(f"Geocoding error: {e}")
            return None


@mcp.tool()
async def get_current_weather(city: str) -> str:
    """
    Get the current weather for a specific city.
    
    Args:
        city: Name of the city (e.g., "Paris", "New York", "Tokyo")
    
    Returns:
        Current weather information including temperature, conditions, wind speed, and humidity
    """
    # Get coordinates for the city
    coords = await get_coordinates(city)
    print(f"coords: {coords}")
    if not coords:
        return f"Error: Could not find coordinates for city '{city}'"
    
    # Fetch weather data
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{BASE_URL}/forecast",
                params={
                    "latitude": coords["latitude"],
                    "longitude": coords["longitude"],
                    "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
                    "temperature_unit": "celsius",
                    "wind_speed_unit": "kmh"
                }
            )
            response.raise_for_status()
            data = response.json()
            print(f"get wheather data:\n {data}")
            
            current = data["current"]
            print(f"current:\n {current}")
            
            # Weather code mapping (simplified)
            weather_codes = {
                0: "Clear sky",
                1: "Mainly clear",
                2: "Partly cloudy",
                3: "Overcast",
                45: "Foggy",
                48: "Depositing rime fog",
                51: "Light drizzle",
                53: "Moderate drizzle",
                55: "Dense drizzle",
                61: "Slight rain",
                63: "Moderate rain",
                65: "Heavy rain",
                71: "Slight snow",
                73: "Moderate snow",
                75: "Heavy snow",
                80: "Slight rain showers",
                81: "Moderate rain showers",
                82: "Violent rain showers",
                95: "Thunderstorm",
                96: "Thunderstorm with slight hail",
                99: "Thunderstorm with heavy hail"
            }
            
            weather_desc = weather_codes.get(current["weather_code"], "Unknown")
            
            result = f"""Current Weather in {coords['name']}, {coords['country']}:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🌡️  Temperature: {current['temperature_2m']}°C (Feels like: {current['apparent_temperature']}°C)
☁️  Conditions: {weather_desc}
💧 Humidity: {current['relative_humidity_2m']}%
💨 Wind Speed: {current['wind_speed_10m']} km/h
🌧️  Precipitation: {current['precipitation']} mm

Last updated: {current['time']}
"""
            return result
            
        except Exception as e:
            return f"Error fetching weather data: {str(e)}"


@mcp.tool()
async def get_weather_forecast(city: str, days: int = 7) -> str:
    """
    Get weather forecast for a specific city for the next few days.
    
    Args:
        city: Name of the city (e.g., "Paris", "New York", "Tokyo")
        days: Number of days to forecast (1-16, default: 7)
    
    Returns:
        Weather forecast including daily temperature highs/lows and conditions
    """
    if days < 1 or days > 16:
        return "Error: Days must be between 1 and 16"
    
    # Get coordinates for the city
    coords = await get_coordinates(city)
    if not coords:
        return f"Error: Could not find coordinates for city '{city}'"
    
    # Fetch forecast data
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{BASE_URL}/forecast",
                params={
                    "latitude": coords["latitude"],
                    "longitude": coords["longitude"],
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code,wind_speed_10m_max",
                    "temperature_unit": "celsius",
                    "wind_speed_unit": "kmh",
                    "forecast_days": days
                }
            )
            response.raise_for_status()
            data = response.json()
            
            daily = data["daily"]
            
            # Weather code mapping
            weather_codes = {
                0: "☀️ Clear", 1: "🌤️ Mainly clear", 2: "⛅ Partly cloudy",
                3: "☁️ Overcast", 45: "🌫️ Foggy", 51: "🌦️ Light drizzle",
                61: "🌧️ Slight rain", 63: "🌧️ Moderate rain", 65: "🌧️ Heavy rain",
                71: "🌨️ Slight snow", 73: "🌨️ Moderate snow", 75: "🌨️ Heavy snow",
                80: "🌦️ Rain showers", 95: "⛈️ Thunderstorm"
            }
            
            result = f"{days}-Day Weather Forecast for {coords['name']}, {coords['country']}:\n"
            result += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            
            for i in range(days):
                date = daily["time"][i]
                temp_max = daily["temperature_2m_max"][i]
                temp_min = daily["temperature_2m_min"][i]
                precip = daily["precipitation_sum"][i]
                wind = daily["wind_speed_10m_max"][i]
                code = daily["weather_code"][i]
                weather = weather_codes.get(code, "❓ Unknown")
                
                result += f"📅 {date}\n"
                result += f"   {weather}\n"
                result += f"   🌡️  High: {temp_max}°C | Low: {temp_min}°C\n"
                result += f"   💨 Max Wind: {wind} km/h | 🌧️  Precip: {precip} mm\n\n"
            
            return result
            
        except Exception as e:
            return f"Error fetching forecast data: {str(e)}"


@mcp.tool()
async def check_travel_weather(city: str, travel_date: str) -> str:
    """
    Check if the weather is suitable for travel on a specific date.
    Provides travel recommendations based on forecast.
    
    Args:
        city: Name of the destination city
        travel_date: Date in YYYY-MM-DD format (within next 16 days)
    
    Returns:
        Weather conditions and travel suitability assessment
    """
    coords = await get_coordinates(city)
    if not coords:
        return f"Error: Could not find coordinates for city '{city}'"
    
    # Parse travel date
    try:
        target_date = datetime.strptime(travel_date, "%Y-%m-%d")
        today = datetime.now()
        days_ahead = (target_date - today).days
        
        if days_ahead < 0:
            return "Error: Travel date is in the past"
        if days_ahead > 16:
            return "Error: Can only forecast up to 16 days ahead"
            
    except ValueError:
        return "Error: Invalid date format. Use YYYY-MM-DD"
    
    # Fetch forecast
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{BASE_URL}/forecast",
                params={
                    "latitude": coords["latitude"],
                    "longitude": coords["longitude"],
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code,wind_speed_10m_max",
                    "temperature_unit": "celsius",
                    "wind_speed_unit": "kmh",
                    "forecast_days": days_ahead + 1
                }
            )
            response.raise_for_status()
            data = response.json()
            
            daily = data["daily"]
            idx = days_ahead
            
            temp_max = daily["temperature_2m_max"][idx]
            temp_min = daily["temperature_2m_min"][idx]
            precip = daily["precipitation_sum"][idx]
            wind = daily["wind_speed_10m_max"][idx]
            code = daily["weather_code"][idx]
            
            # Travel suitability logic
            suitability = "Good"
            concerns = []
            
            if precip > 10:
                suitability = "Fair"
                concerns.append("⚠️ Significant rainfall expected")
            if precip > 20:
                suitability = "Poor"
                concerns.append("❌ Heavy rain likely - consider indoor activities")
            if wind > 40:
                concerns.append("⚠️ Strong winds expected")
            if temp_max > 35:
                concerns.append("⚠️ Very hot - stay hydrated")
            if temp_max < 5:
                concerns.append("⚠️ Cold weather - dress warmly")
            if code >= 95:
                suitability = "Poor"
                concerns.append("❌ Thunderstorms expected")
            
            if not concerns:
                concerns.append("✅ Good conditions for travel")
            
            result = f"""Travel Weather Assessment for {coords['name']} on {travel_date}:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 Overall Suitability: {suitability}

📊 Forecast:
   🌡️  Temperature: {temp_min}°C to {temp_max}°C
   🌧️  Precipitation: {precip} mm
   💨 Max Wind: {wind} km/h

💡 Travel Tips:
"""
            for concern in concerns:
                result += f"   {concern}\n"
            
            return result
            
        except Exception as e:
            return f"Error fetching weather data: {str(e)}"


if __name__ == "__main__":
    # Run the MCP server
    mcp.run(transport="streamable-http")