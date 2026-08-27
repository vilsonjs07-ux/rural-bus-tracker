# api/weather.py — Weather proxy using open-meteo.com (free, no API key)
#
# Rural Weather Alert (Supporting Feature):
# Checks current weather at given coordinates and returns a human-readable
# warning if conditions may delay buses (heavy rain, storm, fog, etc.)
#
# open-meteo.com is completely free with no registration or API key.

import time
import requests
from flask import Blueprint, request, jsonify
from config import WEATHER_API_URL, WEATHER_CACHE_SECS

weather_bp = Blueprint("weather", __name__)

# Simple in-memory cache: (lat_rounded, lng_rounded) → (timestamp, data)
_cache: dict = {}

# WMO Weather interpretation codes that indicate potential bus delays
DELAY_CODES = {
    51, 53, 55,           # Drizzle
    61, 63, 65,           # Rain
    71, 73, 75, 77,       # Snow
    80, 81, 82,           # Rain showers
    85, 86,               # Snow showers
    95, 96, 99,           # Thunderstorm
}

WMO_DESCRIPTIONS = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Heavy thunderstorm with hail",
}


@weather_bp.route("/api/weather", methods=["GET"])
def get_weather():
    lat = request.args.get("lat", type=float)
    lng = request.args.get("lng", type=float)

    if lat is None or lng is None:
        return jsonify({"success": False, "error": "lat and lng required"}), 400

    # Cache key: round to 2 decimal places (~1 km resolution)
    cache_key = (round(lat, 2), round(lng, 2))
    now = time.time()
    if cache_key in _cache and (now - _cache[cache_key][0]) < WEATHER_CACHE_SECS:
        return jsonify(_cache[cache_key][1])

    try:
        resp = requests.get(
            WEATHER_API_URL,
            params={
                "latitude":  lat,
                "longitude": lng,
                "current":   "temperature_2m,weathercode,windspeed_10m,precipitation",
                "timezone":  "Asia/Kolkata",
            },
            timeout=5,
        )
        resp.raise_for_status()
        raw = resp.json()
    except Exception as e:
        return jsonify({"success": False, "error": f"Weather API error: {e}"}), 502

    current = raw.get("current", {})
    code    = current.get("weathercode", 0)
    desc    = WMO_DESCRIPTIONS.get(code, "Unknown")
    temp    = current.get("temperature_2m", "N/A")
    wind    = current.get("windspeed_10m", 0)
    precip  = current.get("precipitation", 0)

    may_delay = code in DELAY_CODES or wind > 50

    alert_msg = None
    if may_delay:
        if code in {95, 96, 99}:
            alert_msg = f"⚡ Thunderstorm alert — buses may be significantly delayed or cancelled."
        elif code in {61, 63, 65, 80, 81, 82}:
            alert_msg = f"🌧️ Heavy rain — bus may be delayed. Check live ETA."
        elif wind > 50:
            alert_msg = f"💨 Strong winds ({wind} km/h) — travel may be affected."
        else:
            alert_msg = f"🌦️ {desc} — minor delays possible."

    result = {
        "success":      True,
        "temperature":  temp,
        "description":  desc,
        "wind_kmh":     wind,
        "precipitation_mm": precip,
        "may_delay_buses":  may_delay,
        "alert_message":    alert_msg,
    }
    _cache[cache_key] = (now, result)
    return jsonify(result)
