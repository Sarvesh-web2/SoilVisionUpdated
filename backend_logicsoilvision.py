import random
import time
from typing import Dict, List, Optional, Tuple

import requests

GEOCODING_URL = "http://api.openweathermap.org/geo/1.0/direct"
REVERSE_GEOCODING_URL = "http://api.openweathermap.org/geo/1.0/reverse"
ONECALL_URL = "https://api.openweathermap.org/data/3.0/onecall"
CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"


def process_image_and_predict(image_file):
    """Simulate CV soil analysis; returns dummy values (placeholder for real model)."""
    time.sleep(2)  # Simulate processing latency
    soil_types = ["Loamy", "Clay", "Sandy", "Red Soil", "Black Soil"]
    return random.choice(soil_types), 0.88, "Medium-High"


def get_coordinates_from_city(city_name: str, api_key: str, *, limit: int = 1) -> Tuple[float, float, str]:
    """Resolve a city name to latitude/longitude using OpenWeatherMap Geocoding API."""
    if not city_name:
        raise ValueError("City name is required to fetch coordinates.")

    params = {"q": city_name, "limit": limit, "appid": api_key}
    
    try:
        response = requests.get(GEOCODING_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except requests.Timeout:
        raise RuntimeError("Request timed out. Please check your internet connection and try again.")
    except requests.ConnectionError:
        raise RuntimeError("Could not connect to the weather service. Please check your internet connection.")
    except requests.HTTPError as e:
        if response.status_code == 401:
            raise ValueError("Invalid API key. Please check your OpenWeatherMap API key.")
        elif response.status_code == 429:
            raise RuntimeError("API rate limit exceeded. Please wait a moment and try again.")
        else:
            raise RuntimeError(f"Weather service error: {e}")

    if not data:
        raise ValueError(f"Could not locate '{city_name}'. Try another city or include the country code (e.g., 'Vellore, IN').")

    top_hit = data[0]
    lat = float(top_hit["lat"])
    lon = float(top_hit["lon"])
    display_name_parts = [top_hit.get("name"), top_hit.get("state"), top_hit.get("country")]
    display_name = ", ".join(part for part in display_name_parts if part)
    return lat, lon, display_name


def get_weather_onecall(api_key: str, lat: float, lon: float, *, units: str = "metric", exclude: str = "minutely,alerts") -> Dict:
    """Get weather data using OneCall API 3.0."""
    params = {"lat": lat, "lon": lon, "appid": api_key, "units": units, "exclude": exclude}
    
    try:
        response = requests.get(ONECALL_URL, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.Timeout:
        raise RuntimeError("Request timed out. Please check your internet connection and try again.")
    except requests.ConnectionError:
        raise RuntimeError("Could not connect to the weather service. Please check your internet connection.")
    except requests.HTTPError as e:
        if response.status_code == 401:
            raise ValueError("Invalid API key. Please check your OpenWeatherMap API key.")
        elif response.status_code == 429:
            raise RuntimeError("API rate limit exceeded. Please wait a moment and try again.")
        raise  # Re-raise to be caught by fallback logic


def get_current_weather(api_key: str, lat: float, lon: float, *, units: str = "metric") -> Dict:
    """Get current weather data using the free tier API."""
    params = {"lat": lat, "lon": lon, "appid": api_key, "units": units}
    
    try:
        response = requests.get(CURRENT_WEATHER_URL, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.Timeout:
        raise RuntimeError("Request timed out. Please check your internet connection and try again.")
    except requests.ConnectionError:
        raise RuntimeError("Could not connect to the weather service. Please check your internet connection.")
    except requests.HTTPError as e:
        if response.status_code == 401:
            raise ValueError("Invalid API key. Please check your OpenWeatherMap API key.")
        elif response.status_code == 429:
            raise RuntimeError("API rate limit exceeded. Please wait a moment and try again.")
        else:
            raise RuntimeError(f"Weather service error: {e}")


def reverse_geocode(lat: float, lon: float, api_key: str, *, limit: int = 1) -> Optional[str]:
    """Convert coordinates to location name."""
    params = {"lat": lat, "lon": lon, "limit": limit, "appid": api_key}
    
    try:
        response = requests.get(REVERSE_GEOCODING_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
    except (requests.Timeout, requests.ConnectionError, requests.HTTPError):
        return None

    if not data:
        return None

    top_hit = data[0]
    parts = [top_hit.get("name"), top_hit.get("state"), top_hit.get("country")]
    label = ", ".join(part for part in parts if part)
    return label or None


def _format_rainfall_series(daily: List[Dict]) -> List[float]:
    """Extract rainfall data from daily forecast."""
    rainfall = []
    for day in daily[:7]:
        value = day.get("rain") or 0
        rainfall.append(round(float(value), 2))
    
    # Pad with zeros if less than 7 days
    while len(rainfall) < 7:
        rainfall.append(0.0)
    
    return rainfall


def _build_summary(current: Dict, daily: List[Dict], *, lat: float, lon: float, location_label: str) -> Dict:
    """Build a standardized weather summary dictionary."""
    weather_desc = ""
    if current.get("weather"):
        weather_desc = current["weather"][0].get("description", "").title()

    forecast_desc = weather_desc
    if daily and daily[0].get("weather"):
        forecast_desc = daily[0]["weather"][0].get("description", "").title()

    feels_like = current.get("feels_like")
    rainfall_series = _format_rainfall_series(daily)

    return {
        "location": location_label,
        "temperature": round(float(current.get("temp", 0)), 1),
        "feels_like": round(float(feels_like), 1) if feels_like is not None else None,
        "humidity": int(current.get("humidity", 0) or 0),
        "weather_summary": weather_desc,
        "rainfall_forecast": forecast_desc,
        "rainfall_data": rainfall_series,
        "lat": lat,
        "lon": lon,
    }


def get_weather_data(
    city_name: Optional[str], 
    api_key: str, 
    *, 
    lat: Optional[float] = None, 
    lon: Optional[float] = None, 
    units: str = "metric"
) -> Dict:
    """
    Return a weather summary dict using either a city name or explicit coordinates.
    
    Args:
        city_name: Name of the city (optional if lat/lon provided)
        api_key: OpenWeatherMap API key
        lat: Latitude (optional)
        lon: Longitude (optional)
        units: Temperature units (default: metric)
    
    Returns:
        Dictionary with weather information
    """
    resolved_label = city_name or "Current Location"

    # Get coordinates if not provided
    if lat is None or lon is None:
        lat, lon, resolved_label = get_coordinates_from_city(resolved_label, api_key)

    # Try to get a better location name if using coordinates
    if lat is not None and lon is not None and not city_name:
        resolved = reverse_geocode(lat, lon, api_key)
        if resolved:
            resolved_label = resolved

    # Try OneCall API first (if available), fallback to free tier
    try:
        onecall = get_weather_onecall(api_key, lat, lon, units=units)
        current = onecall.get("current", {})
        daily = onecall.get("daily", [])
    except requests.HTTPError:
        # OneCall API not available (requires subscription), use free tier
        current_weather = get_current_weather(api_key, lat, lon, units=units)
        daily = []
        
        # Normalize the current weather data structure
        main_block = current_weather.get("main", {})
        wind_block = current_weather.get("wind", {})
        weather_block = current_weather.get("weather") or []
        
        current = {
            "temp": main_block.get("temp"),
            "feels_like": main_block.get("feels_like"),
            "humidity": main_block.get("humidity"),
            "pressure": main_block.get("pressure"),
            "wind_speed": wind_block.get("speed"),
            "wind_deg": wind_block.get("deg"),
            "visibility": current_weather.get("visibility"),
            "weather": weather_block,
        }
        
        if "rain" in current_weather:
            current["rain"] = current_weather["rain"].get("1h", 0)

    return _build_summary(current, daily, lat=lat, lon=lon, location_label=resolved_label)


def generate_llm_recommendation(soil_type: str, weather_data: Dict) -> str:
    """
    Produce a simple text summary combining soil insights with live weather.
    
    Args:
        soil_type: Type of soil detected
        weather_data: Weather information dictionary
    
    Returns:
        Formatted recommendation string
    """
    location = weather_data.get("location", "your area")
    temp = weather_data.get("temperature")
    humidity = weather_data.get("humidity")
    weather = weather_data.get("weather_summary", "current conditions")

    temp_fragment = f"{temp}°C" if temp is not None else "unknown temperature"
    humidity_fragment = f"{humidity}% humidity" if humidity is not None else "unknown humidity"

    # Enhanced recommendations based on soil type
    crop_recommendations = {
        "Loamy": "Rice, Sugarcane, Wheat, Cotton",
        "Clay": "Rice, Wheat, Pulses, Millets",
        "Sandy": "Groundnut, Watermelon, Carrots, Potatoes",
        "Red Soil": "Groundnut, Cotton, Wheat, Pulses",
        "Black Soil": "Cotton, Sugarcane, Jowar, Wheat"
    }
    
    fertilizer_recommendations = {
        "Loamy": "NPK 10-20-10 to boost nitrogen",
        "Clay": "Organic compost and NPK 8-16-8",
        "Sandy": "Organic matter and NPK 12-12-12",
        "Red Soil": "Lime and NPK 10-26-26",
        "Black Soil": "Gypsum and NPK 15-15-15"
    }
    
    crops = crop_recommendations.get(soil_type, "Rice, Sugarcane, Wheat")
    fertilizer = fertilizer_recommendations.get(soil_type, "NPK 10-20-10 to boost nitrogen")

    return (
        f"Based on the **{soil_type}** soil profile and {weather.lower()} in **{location}** "
        f"({temp_fragment}, {humidity_fragment}):\n\n"
        f"* **Recommended Crops:** {crops}.\n"
        f"* **Fertilizer:** Use {fertilizer}.\n"
        f"* **Irrigation:** Soil moisture is decent; adjust schedules if rainfall changes."
    )
