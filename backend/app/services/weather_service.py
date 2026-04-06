from __future__ import annotations

import asyncio
from datetime import date, timedelta

import httpx

OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


async def fetch_weather_timeseries(lat: float, lon: float, days: int = 180) -> dict[str, list[float]]:
    end_date = date.today()
    start_date = end_date - timedelta(days=days)

    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": "temperature_2m_mean,precipitation_sum",
        "timezone": "UTC",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(OPEN_METEO_ARCHIVE_URL, params=params)
        response.raise_for_status()
        payload = response.json().get("daily", {})

    rainfall = [float(x or 0.0) for x in payload.get("precipitation_sum", [])]
    temperature = [float(x or 0.0) for x in payload.get("temperature_2m_mean", [])]
    return {"rainfall": rainfall, "temperature": temperature}


def _coords_from_seed(seed_value: str) -> tuple[float, float]:
    # Expected format used by routes: "{parcel_id}:{lat}:{lon}"
    parts = seed_value.split(":")
    if len(parts) < 3:
        raise ValueError("Seed value does not contain lat/lon")
    return float(parts[-2]), float(parts[-1])


def get_recent_rainfall_mm(seed_value: str) -> float:
    lat, lon = _coords_from_seed(seed_value)
    rainfall = asyncio.run(fetch_weather_timeseries(lat, lon, days=30))["rainfall"]
    return round(float(sum(rainfall[-7:])), 2) if rainfall else 0.0


def get_normal_rainfall_mm(seed_value: str) -> float:
    lat, lon = _coords_from_seed(seed_value)
    rainfall = asyncio.run(fetch_weather_timeseries(lat, lon, days=180))["rainfall"]
    if not rainfall:
        return 0.0
    # 30-day climatology proxy from last 180 days.
    return round(float(sum(rainfall) / max(len(rainfall), 1) * 30.0), 2)


def get_temperature_celsius(seed_value: str) -> float:
    lat, lon = _coords_from_seed(seed_value)
    temperature = asyncio.run(fetch_weather_timeseries(lat, lon, days=30))["temperature"]
    return round(float(sum(temperature[-7:]) / max(len(temperature[-7:]), 1)), 2) if temperature else 0.0

