"""Keyless public HTTP API tool using Open-Meteo (geocoding + weather forecast)."""

from __future__ import annotations

from typing import Any, Optional

import httpx


def run_open_meteo(
    location: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    forecast_days: int = 3,
) -> dict[str, Any]:
    """Fetch live weather and marine/port forecast from Open-Meteo without an API key."""
    days = max(1, min(int(forecast_days or 3), 7))
    resolved_name = location or "Coordinates"

    try:
        with httpx.Client(timeout=12.0) as client:
            if (latitude is None or longitude is None) and location:
                geo = client.get(
                    "https://geocoding-api.open-meteo.com/v1/search",
                    params={"name": location, "count": 1, "language": "en", "format": "json"},
                )
                geo.raise_for_status()
                results = geo.json().get("results") or []
                if not results:
                    return {"ok": False, "error": f"Location '{location}' could not be geocoded."}
                top = results[0]
                latitude = float(top["latitude"])
                longitude = float(top["longitude"])
                resolved_name = f"{top.get('name')}, {top.get('country', '')}".strip(", ")

            if latitude is None or longitude is None:
                return {"ok": False, "error": "Provide either 'location' or both 'latitude' and 'longitude'."}

            resp = client.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m",
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
                    "forecast_days": days,
                    "timezone": "UTC",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        return {
            "ok": True,
            "source": "api.open-meteo.com",
            "location": resolved_name,
            "latitude": latitude,
            "longitude": longitude,
            "current": data.get("current", {}),
            "current_units": data.get("current_units", {}),
            "daily": data.get("daily", {}),
            "daily_units": data.get("daily_units", {}),
        }
    except Exception as exc:
        return {"ok": False, "error": f"Open-Meteo HTTP request failed: {exc}"}
