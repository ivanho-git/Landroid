from __future__ import annotations

import asyncio
import base64
import os
from datetime import date
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

# Load .env from backend directory
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

PLANET_DATA_API_BASE = "https://api.planet.com/data/v1"


class PlanetAPIError(RuntimeError):
    pass


def _planet_auth_header() -> dict[str, str]:
    api_key = os.getenv("PLANET_API_KEY", "").strip()
    if not api_key:
        raise PlanetAPIError("PLANET_API_KEY is not configured")
    token = base64.b64encode(f"{api_key}:".encode("utf-8")).decode("utf-8")
    return {"Authorization": f"Basic {token}"}


def _date_range(start_date: date, end_date: date) -> dict[str, Any]:
    return {
        "type": "DateRangeFilter",
        "field_name": "acquired",
        "config": {
            "gte": f"{start_date.isoformat()}T00:00:00Z",
            "lte": f"{end_date.isoformat()}T23:59:59Z",
        },
    }


def _cloud_filter(max_cloud_cover: float) -> dict[str, Any]:
    return {
        "type": "RangeFilter",
        "field_name": "cloud_cover",
        "config": {"lte": max_cloud_cover},
    }


def _geometry_filter(geojson_polygon: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "GeometryFilter",
        "field_name": "geometry",
        "config": geojson_polygon,
    }


async def search_scenes(
    geojson_polygon: dict[str, Any],
    start_date: date,
    end_date: date,
    item_type: str = "PSScene",
    max_cloud_cover: float = 0.2,
    limit: int = 8,
) -> list[dict[str, Any]]:
    payload = {
        "item_types": [item_type],
        "filter": {
            "type": "AndFilter",
            "config": [
                _geometry_filter(geojson_polygon),
                _date_range(start_date, end_date),
                _cloud_filter(max_cloud_cover),
            ],
        },
    }

    headers = {"Content-Type": "application/json", **_planet_auth_header()}
    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(f"{PLANET_DATA_API_BASE}/quick-search", json=payload, headers=headers)
        response.raise_for_status()
        features = response.json().get("features", [])

    # Sort by acquisition date and keep a practical upper bound for processing latency.
    features.sort(key=lambda x: x.get("properties", {}).get("acquired", ""))
    return features[: max(limit, 1)]


async def activate_and_get_download_url(
    item_type: str,
    item_id: str,
    asset_type: str = "ortho_analytic_4b_sr",
    max_wait_seconds: int = 180,
) -> str:
    headers = _planet_auth_header()
    assets_url = f"{PLANET_DATA_API_BASE}/item-types/{item_type}/items/{item_id}/assets"

    async with httpx.AsyncClient(timeout=45.0, headers=headers) as client:
        assets_resp = await client.get(assets_url)
        assets_resp.raise_for_status()
        assets_payload = assets_resp.json()
        asset = assets_payload.get(asset_type)
        if not asset:
            available = ", ".join(sorted(k for k in assets_payload.keys() if not k.startswith("_")))
            raise PlanetAPIError(f"Asset '{asset_type}' not available. Available assets: {available}")

        status_value = asset.get("status")
        if status_value != "active":
            activate_link = asset.get("_links", {}).get("activate")
            if activate_link:
                activate_resp = await client.get(activate_link)
                if activate_resp.status_code not in {200, 202, 204}:
                    raise PlanetAPIError(f"Asset activation failed with status {activate_resp.status_code}")

            deadline = asyncio.get_event_loop().time() + max_wait_seconds
            while asyncio.get_event_loop().time() < deadline:
                poll_resp = await client.get(assets_url)
                poll_resp.raise_for_status()
                poll_payload = poll_resp.json().get(asset_type, {})
                status_value = poll_payload.get("status")
                if status_value == "active":
                    asset = poll_payload
                    break
                await asyncio.sleep(3)
            else:
                raise PlanetAPIError("Timed out waiting for Planet asset activation")

        location = asset.get("location") or asset.get("_links", {}).get("location")
        if not location:
            raise PlanetAPIError("Planet asset does not provide a downloadable location URL")
        return location


async def download_asset_to_file(download_url: str, output_path: str) -> None:
    headers = _planet_auth_header()
    async with httpx.AsyncClient(timeout=120.0, headers=headers, follow_redirects=True) as client:
        async with client.stream("GET", download_url) as response:
            response.raise_for_status()
            with open(output_path, "wb") as output_file:
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    output_file.write(chunk)

