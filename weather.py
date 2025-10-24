"""
Simple weather client using OpenStreetMap Nominatim for geocoding
and Open-Meteo for current weather + forecast (no API key required).
"""
from datetime import datetime
import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_CODE_MAP = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Drizzle: Light",
    53: "Drizzle: Moderate",
    55: "Drizzle: Dense",
    56: "Freezing Drizzle",
    57: "Freezing Drizzle (dense)",
    61: "Rain: Slight",
    63: "Rain: Moderate",
    65: "Rain: Heavy",
    66: "Freezing Rain",
    67: "Freezing Rain (heavy)",
    71: "Snow: Slight",
    73: "Snow: Moderate",
    75: "Snow: Heavy",
    77: "Snow Grains",
    80: "Rain Showers: Slight",
    81: "Rain Showers: Moderate",
    82: "Rain Showers: Violent",
    85: "Snow Showers: Slight",
    86: "Snow Showers: Heavy",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def geocode(city: str):
    """Return (lat, lon, display_name) for a city using Nominatim. Raises RuntimeError on failure."""
    params = {
        "q": city,
        "format": "json",
        "limit": 1,
    }
    headers = {
        "User-Agent": "python-weather-app/1.0 (contact: example)"
    }
    resp = requests.get(NOMINATIM_URL, params=params, headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    if not data:
        raise RuntimeError(f"Location not found: {city}")
    item = data[0]
    return float(item["lat"]), float(item["lon"]), item.get("display_name", city)


def fetch_weather(lat: float, lon: float):
    """Fetch current weather and daily forecast from Open-Meteo.

    Returns a dict with keys: current, daily, timezone, latitude, longitude
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": True,
        "daily": ",".join([
            "temperature_2m_max",
            "temperature_2m_min",
            "sunrise",
            "sunset",
            "weathercode",
        ]),
        "timezone": "auto",
    }
    resp = requests.get(OPEN_METEO_URL, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    # Normalize
    current = data.get("current_weather", {})
    daily = data.get("daily", {})
    timezone = data.get("timezone", "UTC")

    # Turn daily arrays into list of dicts
    days = []
    dates = daily.get("time", [])
    for i, d in enumerate(dates):
        days.append({
            "date": d,
            "temp_max": daily.get("temperature_2m_max", [None])[i],
            "temp_min": daily.get("temperature_2m_min", [None])[i],
            "sunrise": daily.get("sunrise", [None])[i],
            "sunset": daily.get("sunset", [None])[i],
            "weathercode": daily.get("weathercode", [None])[i],
        })

    return {
        "latitude": data.get("latitude", lat),
        "longitude": data.get("longitude", lon),
        "timezone": timezone,
        "current": current,
        "daily": days,
    }


def describe_weather(code: int) -> str:
    return WEATHER_CODE_MAP.get(code, f"Code {code}")


if __name__ == "__main__":
    # quick local test
    lat, lon, name = geocode("Berlin")
    print("Location:", name, lat, lon)
    w = fetch_weather(lat, lon)
    print("Current:", w["current"])