"""Live rainfall and weather risk feed via Open-Meteo with TTL cache and fallback."""

import time
import httpx

from .logging_config import get_logger

logger = get_logger(__name__)

DISTRICT_COORDS: dict[str, tuple[float, float]] = {
    "Colombo": (6.9271, 79.8612),
    "Ratnapura": (6.6828, 80.3992),
    "Kegalle": (7.2513, 80.3464),
    "Kalutara": (6.5854, 79.9607),
    "Galle": (6.0535, 80.2210),
    "Matara": (5.9549, 80.5550),
    "Kandy": (7.2906, 80.6337),
    "Nuwara Eliya": (6.9497, 80.7891),
    "Badulla": (6.9934, 81.0550),
}

CACHE_TTL_SECONDS = 300
_weather_cache: dict[str, object] = {"expires_at": 0.0, "data": None}


def _classify_rain_risk(precipitation_mm: float) -> str:
    if precipitation_mm >= 15.0:
        return "high_rain_alert"
    if precipitation_mm >= 4.0:
        return "elevated"
    return "normal"


def clear_weather_cache() -> None:
    """Reset the in-memory weather cache (useful for tests)."""
    _weather_cache["expires_at"] = 0.0
    _weather_cache["data"] = None


def fetch_live_weather(timeout_seconds: float = 4.0) -> dict:
    """
    Fetch current precipitation and temperature for all 9 supported districts
    from Open-Meteo. Falls back gracefully if network access is unavailable.
    """
    now = time.time()
    if _weather_cache["data"] is not None and now < float(_weather_cache["expires_at"]):
        return _weather_cache["data"]  # type: ignore[return-value]

    lats = ",".join(str(coords[0]) for coords in DISTRICT_COORDS.values())
    lons = ",".join(str(coords[1]) for coords in DISTRICT_COORDS.values())
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lats}&longitude={lons}"
        "&current=temperature_2m,precipitation,rain"
        "&timezone=Asia%2FColombo"
    )

    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            resp = client.get(url)
            resp.raise_for_status()
            payload = resp.json()

        items = payload if isinstance(payload, list) else [payload]
        districts = []
        for area, item in zip(DISTRICT_COORDS.keys(), items):
            current = item.get("current", {})
            precip = float(current.get("precipitation", 0.0) or 0.0)
            temp = float(current.get("temperature_2m", 0.0) or 0.0)
            districts.append(
                {
                    "area": area,
                    "temperature_c": round(temp, 1),
                    "precipitation_mm": round(precip, 2),
                    "risk_level": _classify_rain_risk(precip),
                    "observed_at": current.get("time", ""),
                }
            )

        result = {
            "status": "live",
            "source": "open-meteo",
            "districts": districts,
        }
        _weather_cache["data"] = result
        _weather_cache["expires_at"] = now + CACHE_TTL_SECONDS
        return result
    except Exception as exc:
        logger.warning("Open-Meteo live weather unavailable, using fallback: %s", exc)
        return {
            "status": "fallback",
            "source": "offline-fallback",
            "districts": [
                {
                    "area": area,
                    "temperature_c": None,
                    "precipitation_mm": None,
                    "risk_level": "unknown",
                    "observed_at": "",
                }
                for area in DISTRICT_COORDS
            ],
        }
