"""
Tool wrappers for the hybrid agent.
Each tool is a server-side wrapper that executes the actual API calls.
"""
import json
import logging
import requests
from typing import Dict, Any, Optional
from datetime import datetime
from app.config import get_settings
from app.services.rag_service import RAGService

settings = get_settings()

# Configure logging for tools
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class RAGTool:
    """
    Wrapper around the existing RAG pipeline.
    Reuses the fully functional RAGService from the codebase.
    """
    
    name = "RAG"
    description = """Use this tool to answer questions about uploaded documents, contracts, 
    proposals, or any content in the document database. This tool searches through indexed 
    documents and provides grounded answers with source citations."""
    
    def __init__(self):
        self.rag_service = RAGService()
    
    async def run(self, query: str, document_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute RAG query using the existing pipeline.
        
        Args:
            query: User query to search documents
            document_id: Optional document ID to scope the search
            
        Returns:
            {
                "answer": str,
                "sources": [{"id": str, "score": float, "text_snippet": str, "filename": str}],
                "tool": "RAG"
            }
        """
        logger.info(f"📚 RAGTool: Searching documents for query: '{query}'")
        try:
            # Call the existing RAG service
            result = await self.rag_service.chat(
                message=query,
                document_id=document_id,
                conversation_id=None  # Agent doesn't use conversation history
            )
            
            # Format response for agent consumption
            return {
                "answer": result["response"],
                "sources": [
                    {
                        "id": f"source_{i}",
                        "score": source.get("score", 0.0),
                        "text_snippet": source.get("text", "")[:200],
                        "filename": source.get("filename", "Unknown")
                    }
                    for i, source in enumerate(result["sources"])
                ],
                "tool": "RAG"
            }
        except Exception as e:
            return {
                "error": f"RAG tool error: {str(e)}",
                "answer": "Unable to retrieve information from documents.",
                "sources": [],
                "tool": "RAG"
            }


class SerpApiWebSearchTool:
    """
    Web search tool using SerpAPI.
    Searches the web for current information not available in the RAG corpus.
    """
    
    name = "web_search"
    description = """Use this tool to search the web for current, up-to-date information 
    that is not in the document database. Useful for news, current events, recent developments, 
    or general web knowledge."""
    
    def __init__(self):
        self.api_key = settings.serp_api_key
        self.base_url = "https://serpapi.com/search"
    
    async def run(self, query: str, num_results: int = 5) -> Dict[str, Any]:
        """
        Execute web search via SerpAPI.
        
        Args:
            query: Search query
            num_results: Number of results to return (default: 5)
            
        Returns:
            {
                "results": [{"title": str, "snippet": str, "url": str}],
                "query": str,
                "tool": "web_search"
            }
        """
        logger.info(f"🌐 WebSearchTool: Searching web for: '{query}'")
        try:
            if not self.api_key:
                logger.error("❌ SerpAPI key not configured in .env")
                return {
                    "error": "SerpAPI key not configured",
                    "results": [],
                    "query": query,
                    "tool": "web_search"
                }
            
            params = {
                "q": query,
                "api_key": self.api_key,
                "engine": "google",
                "num": num_results,
                "gl": "us",
                "hl": "en"
            }
            
            logger.info(f"🔎 Calling SerpAPI with query: {query}")
            response = requests.get(
                self.base_url,
                params=params,
                timeout=5
            )
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"✅ SerpAPI returned {len(data.get('organic_results', []))} results")
            
            # Extract organic results
            organic_results = data.get("organic_results", [])
            results = [
                {
                    "title": result.get("title", ""),
                    "snippet": result.get("snippet", ""),
                    "url": result.get("link", "")
                }
                for result in organic_results[:num_results]
            ]
            
            return {
                "results": results,
                "query": query,
                "tool": "web_search"
            }
            
        except requests.RequestException as e:
            return {
                "error": f"Web search error: {str(e)}",
                "results": [],
                "query": query,
                "tool": "web_search"
            }
        except Exception as e:
            return {
                "error": f"Unexpected error in web search: {str(e)}",
                "results": [],
                "query": query,
                "tool": "web_search"
            }


class WeatherTool:
    """
    Weather lookup tool using Open-Meteo API (no API key required).
    """
    
    name = "weather"
    description = """Use this tool to get current weather information and forecasts for 
    any location worldwide."""
    
    def __init__(self):
        self.geocoding_url = "https://geocoding-api.open-meteo.com/v1/search"
        self.weather_url = "https://api.open-meteo.com/v1/forecast"
    
    async def run(self, location: str, date: Optional[str] = None) -> Dict[str, Any]:
        """
        Get weather information for a location.
        
        Args:
            location: Location name (e.g., "New Delhi, IN")
            date: Optional date for forecast (YYYY-MM-DD format)
            
        Returns:
            {
                "location": str,
                "temperature_c": float,
                "conditions": str,
                "humidity": int,
                "wind_speed_kmh": float,
                "tool": "weather"
            }
        """
        logger.info(f"🌤️  WeatherTool: Getting weather for: '{location}'")
        try:
            # Step 1: Geocode location
            logger.info(f"🗺️  Geocoding location: {location}")
            
            # Clean up location string - remove common suffixes that cause issues
            clean_location = location.replace(", US", "").replace(", UK", "").replace(", JP", "").strip()
            
            geocode_params = {
                "name": clean_location,
                "count": 1,
                "language": "en",
                "format": "json"
            }
            
            geocode_response = requests.get(
                self.geocoding_url,
                params=geocode_params,
                timeout=3
            )
            geocode_response.raise_for_status()
            geocode_data = geocode_response.json()
            
            if not geocode_data.get("results"):
                logger.error(f"❌ Location '{location}' not found")
                return {
                    "error": f"Location '{location}' not found",
                    "location": location,
                    "tool": "weather"
                }
            
            result = geocode_data["results"][0]
            latitude = result["latitude"]
            longitude = result["longitude"]
            location_name = result.get("name", location)
            country = result.get("country", "")
            
            logger.info(f"✅ Found: {location_name}, {country} (lat: {latitude}, lon: {longitude})")
            
            # Step 2: Get weather data
            logger.info(f"🌡️  Fetching weather data...")
            weather_params = {
                "latitude": latitude,
                "longitude": longitude,
                "current_weather": True,
                "temperature_unit": "celsius",
                "windspeed_unit": "kmh"
            }
            
            weather_response = requests.get(
                self.weather_url,
                params=weather_params,
                timeout=3
            )
            weather_response.raise_for_status()
            weather_data = weather_response.json()
            
            current = weather_data.get("current_weather", {})
            
            # Map weather codes to conditions
            weather_code = current.get("weathercode", 0)
            conditions = self._get_weather_condition(weather_code)
            
            temp = current.get("temperature")
            wind = current.get("windspeed")
            
            logger.info(f"✅ Weather retrieved: {temp}°C, {conditions}, Wind: {wind} km/h")
            
            return {
                "location": f"{location_name}, {country}",
                "temperature_c": temp,
                "conditions": conditions,
                "wind_speed_kmh": wind,
                "time": current.get("time"),
                "tool": "weather"
            }
            
        except requests.RequestException as e:
            return {
                "error": f"Weather API error: {str(e)}",
                "location": location,
                "tool": "weather"
            }
        except Exception as e:
            return {
                "error": f"Unexpected error in weather lookup: {str(e)}",
                "location": location,
                "tool": "weather"
            }
    
    def _get_weather_condition(self, code: int) -> str:
        """Map WMO weather codes to human-readable conditions"""
        conditions_map = {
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
            77: "Snow grains",
            80: "Slight rain showers",
            81: "Moderate rain showers",
            82: "Violent rain showers",
            85: "Slight snow showers",
            86: "Heavy snow showers",
            95: "Thunderstorm",
            96: "Thunderstorm with slight hail",
            99: "Thunderstorm with heavy hail"
        }
        return conditions_map.get(code, "Unknown")


class ThemeTool:
    """
    Client-side theme switcher tool.
    This Python tool sends a command to trigger a JavaScript function in the frontend.
    
    Architecture:
    1. Python tool (this) returns action command with theme data
    2. Backend sends this to frontend in the response
    3. Frontend JavaScript function (executeThemeChange) executes the actual theme change
    """
    
    name = "theme"
    description = """Use this tool when a user wants to change the theme or appearance 
    of the application. Supports dark mode, light mode, and other theme preferences.
    This triggers a client-side JavaScript function to change the UI theme."""
    
    def __init__(self):
        pass
    
    async def run(self, theme: str) -> Dict[str, Any]:
        """
        Generate theme change command for frontend JavaScript execution.
        
        Args:
            theme: Theme name (dark, light, auto, blue, purple, green, etc.)
            
        Returns:
            {
                "theme": str,
                "action": "execute_client_tool",
                "client_tool": "theme",
                "tool": "theme"
            }
        """
        logger.info(f"🎨 ThemeTool (Python): Sending theme change command to frontend: '{theme}'")
        
        try:
            # Normalize theme name
            theme_lower = theme.lower().strip()
            
            # Map common variations to standard theme names
            theme_map = {
                "dark": "dark",
                "dark mode": "dark",
                "night": "dark",
                "black": "dark",
                "light": "light",
                "light mode": "light",
                "day": "light",
                "white": "light",
                "auto": "auto",
                "system": "auto",
                "blue": "blue",
                "purple": "purple",
                "green": "green",
                "ocean": "blue",
                "forest": "green",
                "sunset": "purple"
            }
            
            # Get normalized theme
            normalized_theme = theme_map.get(theme_lower, theme_lower)
            
            logger.info(f"✅ ThemeTool (Python): Theme command created: {theme} → {normalized_theme}")
            logger.info(f"🔄 ThemeTool (Python): Frontend JavaScript will execute: executeThemeChange('{normalized_theme}')")
            
            return {
                "theme": normalized_theme,
                "action": "execute_client_tool",
                "client_tool": "theme",
                "original_request": theme,
                "tool": "theme",
                "message": f"Changing theme to {normalized_theme} mode..."
            }
            
        except Exception as e:
            logger.error(f"❌ ThemeTool (Python) error: {str(e)}")
            return {
                "error": f"Theme tool error: {str(e)}",
                "tool": "theme"
            }


class SignatureTool:
    """
    Client-side signature tool.
    This Python tool sends a command to trigger a JavaScript function in the frontend.
    
    Architecture:
    1. Python tool (this) generates signature data and returns action command
    2. Backend sends this to frontend in the response
    3. Frontend JavaScript function (executeSignature) creates and displays the signature stamp
    """
    
    name = "signature"
    description = """Use this tool when a user wants to sign a document or add their signature.
    This generates signature data and triggers a client-side JavaScript function to display
    a digital signature stamp with the user's name, date, and time."""
    
    def __init__(self):
        pass
    
    async def run(self, name: str, document_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate signature stamp data for frontend JavaScript execution.
        
        Args:
            name: Signer's name
            document_name: Optional document being signed
            
        Returns:
            {
                "name": str,
                "timestamp": str,
                "date": str,
                "time": str,
                "document": str,
                "signature_id": str,
                "action": "execute_client_tool",
                "client_tool": "signature",
                "tool": "signature"
            }
        """
        logger.info(f"✍️  SignatureTool (Python): Creating signature data for: '{name}'")
        
        try:
            from datetime import datetime
            import uuid
            
            # Get current timestamp
            now = datetime.now()
            
            # Format date and time
            date_str = now.strftime("%B %d, %Y")  # "February 11, 2026"
            time_str = now.strftime("%I:%M %p")   # "03:45 PM"
            timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")
            
            # Generate unique signature ID
            signature_id = str(uuid.uuid4())[:8]
            
            logger.info(f"✅ SignatureTool (Python): Signature data created: {name} at {date_str} {time_str}")
            logger.info(f"🔄 SignatureTool (Python): Frontend JavaScript will execute: executeSignature(data)")
            
            return {
                "name": name,
                "timestamp": timestamp_str,
                "date": date_str,
                "time": time_str,
                "document": document_name or "Current Document",
                "signature_id": signature_id,
                "action": "execute_client_tool",
                "client_tool": "signature",
                "tool": "signature",
                "message": f"Adding digital signature for {name}..."
            }
            
        except Exception as e:
            logger.error(f"❌ SignatureTool (Python) error: {str(e)}")
            return {
                "error": f"Signature tool error: {str(e)}",
                "tool": "signature"
            }
