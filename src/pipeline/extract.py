from __future__ import annotations

import ssl
from datetime import UTC, datetime
from typing import Any

import httpx
import truststore

DEFAULT_CITIES: list[dict[str, Any]] = [
    {"city": "Copenhagen", "latitude": 55.6761, "longitude": 12.5683},
    {"city": "London", "latitude": 51.5074, "longitude": -0.1278},
    {"city": "New York", "latitude": 40.7128, "longitude": -74.0060},
    {"city": "Singapore", "latitude": 1.3521, "longitude": 103.8198},
    {"city": "Tokyo", "latitude": 35.6762, "longitude": 139.6503},
]

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_city_weather(
    client: httpx.Client,
    city: str,
    latitude: float,
    longitude: float,
) -> dict[str, Any]:
    """Fetch current weather conditions for a single city from Open-Meteo."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "precipitation,wind_speed_10m,surface_pressure"
        ),
        "timezone": "UTC",
    }
    response = client.get(OPEN_METEO_URL, params=params, timeout=15.0)
    response.raise_for_status()
    payload = response.json()

    current = payload.get("current", {})
    return {
        "city": city,
        "latitude": payload.get("latitude", latitude),
        "longitude": payload.get("longitude", longitude),
        "observation_time": current.get("time"),
        "temperature_c": current.get("temperature_2m"),
        "apparent_temperature_c": current.get("apparent_temperature"),
        "humidity_pct": current.get("relative_humidity_2m"),
        "precipitation_mm": current.get("precipitation"),
        "wind_speed_kmh": current.get("wind_speed_10m"),
        "surface_pressure_hpa": current.get("surface_pressure"),
        "ingested_at": datetime.now(UTC).isoformat(),
    }


def extract_all(cities: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Fetch current weather for all configured cities."""
    target_cities = cities or DEFAULT_CITIES
    ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    transport = httpx.HTTPTransport(retries=3, verify=ssl_context)
    records: list[dict[str, Any]] = []

    with httpx.Client(transport=transport, verify=ssl_context) as client:
        for entry in target_cities:
            record = fetch_city_weather(
                client=client,
                city=entry["city"],
                latitude=entry["latitude"],
                longitude=entry["longitude"],
            )
            records.append(record)

    return records
