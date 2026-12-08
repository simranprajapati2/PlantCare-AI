"""
Smart Crop Care Features:
1. Disease Severity / Risk Level Assessment (Safe / Medium / High)
2. Interactive 7-Day Care & Spray Reminder Checklist (English & Hindi)
3. Live Weather Disease-Risk Alert via Open-Meteo (free, zero API key)
"""

import json
import time
import urllib.parse
import urllib.request
from typing import Any

_WEATHER_CACHE: dict[tuple[str, str], tuple[float, dict[str, Any]]] = {}
_CACHE_TTL_SECONDS = 600


def assess_severity(disease: str, confidence: float = 0.8, lang: str = "en") -> dict[str, str]:
    d = (disease or "").lower()
    is_hi = lang == "hi"

    if "healthy" in d:
        return {
            "level": "Safe",
            "label": "सुरक्षित (स्वस्थ)" if is_hi else "Safe (Healthy)",
            "color": "green",
            "summary": (
                "फसल की पत्ती स्वस्थ दिख रही है। नियमित देखभाल जारी रखें।"
                if is_hi
                else "Leaf looks healthy. Continue routine field monitoring."
            ),
        }

    high_risk_keywords = (
        "late_blight", "late blight", "blast", "panama", "greening",
        "haunglongbing", "mosaic", "curl", "wilt", "rust", "sigatoka",
    )
    if any(k in d for k in high_risk_keywords):
        return {
            "level": "High",
            "label": "उच्च जोखिम (तुरंत ध्यान दें)" if is_hi else "High Risk (Act Quickly)",
            "color": "red",
            "summary": (
                "यह रोग तेजी से फैल सकता है। संक्रमित पत्तियों को तुरंत अलग करें और विशेषज्ञ से सलाह लें।"
                if is_hi
                else "Fast-spreading condition. Isolate infected foliage promptly and inspect nearby plants."
            ),
        }

    return {
        "level": "Medium",
        "label": "मध्यम जोखिम" if is_hi else "Medium Risk",
        "color": "amber",
        "summary": (
            "प्रारंभिक या मध्यम लक्षण। समय पर छंटाई और सावधानी से इसे रोका जा सकता है।"
            if is_hi
            else "Moderate foliar stress. Timely pruning and preventive care can stop further spread."
        ),
    }


def get_7_day_checklist(plant: str, disease: str, risk_level: str, lang: str = "en") -> list[dict[str, str]]:
    is_hi = lang == "hi"

    if risk_level == "Safe":
        if is_hi:
            return [
                {"id": "d1", "day": "दिन 1", "task": f"{plant} की सभी पत्तियों की ऊपरी व निचली सतह की जांच करें।"},
                {"id": "d3", "day": "दिन 3", "task": "सुबह के समय जड़ों के पास संतुलित सिंचाई करें (पत्तों पर पानी न डालें)।"},
                {"id": "d5", "day": "दिन 5", "task": "खेत या गमले के आसपास से खरपतवार साफ रखें।"},
                {"id": "d7", "day": "दिन 7", "task": "नई पत्तियों की वृद्धि और रंग की दोबारा जांच करें।"},
            ]
        return [
            {"id": "d1", "day": "Day 1", "task": f"Inspect upper and lower surfaces of nearby {plant} leaves."},
            {"id": "d3", "day": "Day 3", "task": "Water at the root zone in the morning; keep foliage dry."},
            {"id": "d5", "day": "Day 5", "task": "Clear weeds and dead leaves around the plant base."},
            {"id": "d7", "day": "Day 7", "task": "Recheck new shoots to confirm continued healthy growth."},
        ]

    if is_hi:
        return [
            {"id": "d1", "day": "दिन 1", "task": f"{plant} ({disease}) की संक्रमित पत्तियों को सावधानी से काटकर नष्ट करें (कम्पोस्ट में न डालें)।"},
            {"id": "d2", "day": "दिन 2", "task": "केवल सुबह जड़ों के पास पानी दें; शाम को ऊपर से छिड़काव बंद करें और केंची को सैनिटाइज करें।"},
            {"id": "d4", "day": "दिन 4", "task": "हल्के मौसम में जैविक नीम तेल या अनुशंसित सुरक्षात्मक स्प्रे का प्रयोग करें।"},
            {"id": "d7", "day": "दिन 7", "task": "नई पत्तियों की दोबारा फोटो खींचकर PlantCare AI से जांच करें।"},
        ]
    return [
        {"id": "d1", "day": "Day 1", "task": f"Prune and safely dispose of severely affected {plant} ({disease}) leaves (do not compost)."},
        {"id": "d2", "day": "Day 2", "task": "Switch to morning root-zone watering and disinfect pruning shears between plants."},
        {"id": "d4", "day": "Day 4", "task": "Apply a recommended organic neem/copper spray or extension-approved treatment."},
        {"id": "d7", "day": "Day 7", "task": "Re-scan fresh upper leaves with PlantCare AI to confirm spread has stopped."},
    ]


def fetch_weather_risk(city: str, lang: str = "en") -> dict[str, Any]:
    clean_city = (city or "").strip()
    if not clean_city:
        raise ValueError("Please enter a city or district name." if lang != "hi" else "कृपया शहर या जिले का नाम दर्ज करें।")

    cache_key = (clean_city.lower(), lang)
    now = time.time()
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and (now - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(clean_city)}&count=1&language=en&format=json"
    with urllib.request.urlopen(urllib.request.Request(geo_url), timeout=6) as resp:
        geo = json.loads(resp.read().decode("utf-8"))

    results = geo.get("results") or []
    if not results:
        raise ValueError(
            f"Location '{clean_city}' not found." if lang != "hi" else f"स्थान '{clean_city}' नहीं मिला।"
        )

    loc = results[0]
    lat, lon = loc["latitude"], loc["longitude"]
    resolved_name = f"{loc.get('name', clean_city)}, {loc.get('country', '')}".strip(", ")

    wx_url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
    )
    with urllib.request.urlopen(urllib.request.Request(wx_url), timeout=6) as resp:
        wx = json.loads(resp.read().decode("utf-8"))

    cur = wx.get("current", {})
    temp = float(cur.get("temperature_2m", 0.0))
    humidity = float(cur.get("relative_humidity_2m", 0.0))
    rain = float(cur.get("precipitation", 0.0))
    wind = float(cur.get("wind_speed_10m", 0.0))

    is_hi = lang == "hi"
    if humidity >= 78 or rain > 0:
        risk_level = "High"
        alert = (
            f"नमी {humidity:.0f}% है — फंगल रोग (ब्लाइट, रस्ट, फफूंदी) तेजी से फैल सकते हैं। शाम को पत्तों पर पानी न दें।"
            if is_hi
            else f"Humidity is {humidity:.0f}% — fungal blight, rust & mildew can spread fast. Avoid evening overhead watering."
        )
    elif temp >= 33 and humidity < 45:
        risk_level = "Medium"
        alert = (
            f"गर्मी ({temp:.1f}°C) और कम नमी ({humidity:.0f}%) के कारण माइट्स व सूखे का तनाव बढ़ सकता है। सुबह जड़ों में पानी दें।"
            if is_hi
            else f"Hot & dry conditions ({temp:.1f}°C, {humidity:.0f}% RH) favor spider mites and leaf scorch. Water early morning."
        )
    else:
        risk_level = "Low"
        alert = (
            f"मौसम सामान्य है ({temp:.1f}°C, नमी {humidity:.0f}%)। साप्ताहिक फसल निरीक्षण जारी रखें।"
            if is_hi
            else f"Weather conditions are favorable ({temp:.1f}°C, {humidity:.0f}% RH). Maintain routine scouting."
        )

    data = {
        "location": resolved_name,
        "temperature_c": round(temp, 1),
        "humidity": round(humidity),
        "precipitation_mm": round(rain, 1),
        "wind_kmh": round(wind, 1),
        "risk_level": risk_level,
        "alert": alert,
    }
    _WEATHER_CACHE[cache_key] = (now, data)
    return data
