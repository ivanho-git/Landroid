from __future__ import annotations

import asyncio

import httpx

SOILGRIDS_URL = "https://rest.isric.org/soilgrids/v2.0/properties/query"


async def fetch_soil_metrics(lat: float, lon: float) -> dict[str, float]:
    params = [
        ("lat", str(lat)),
        ("lon", str(lon)),
        ("property", "phh2o"),
        ("property", "soc"),
        ("depth", "0-5cm"),
        ("value", "mean"),
    ]

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(SOILGRIDS_URL, params=params)
        response.raise_for_status()
        payload = response.json()

    ph = 6.5
    organic_carbon = 1.5
    for layer in payload.get("properties", {}).get("layers", []):
        name = layer.get("name")
        depth_values = layer.get("depths", [{}])[0].get("values", {})
        if name == "phh2o":
            ph = float(depth_values.get("mean", 65)) / 10.0
        elif name == "soc":
            # Soil organic carbon in g/kg scale proxy -> percentage-ish value.
            organic_carbon = float(depth_values.get("mean", 15)) / 10.0

    return {"ph": round(ph, 2), "organic_carbon": round(organic_carbon, 2)}


def _coords_from_seed(seed_value: str) -> tuple[float, float]:
    parts = seed_value.split(":")
    if len(parts) < 3:
        raise ValueError("Seed value does not contain lat/lon")
    return float(parts[-2]), float(parts[-1])


def get_soil_metrics(seed_value: str) -> dict[str, float]:
    lat, lon = _coords_from_seed(seed_value)
    return asyncio.run(fetch_soil_metrics(lat, lon))

