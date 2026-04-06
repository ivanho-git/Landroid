from __future__ import annotations

import asyncio
import os
import random
import tempfile
from datetime import date, timedelta
from typing import Any, Sequence

import numpy as np

from app.services.ndvi_processing_service import compute_ndvi_from_raster
from app.services.planet_service import (
    PlanetAPIError,
    activate_and_get_download_url,
    download_asset_to_file,
    search_scenes,
)


def get_ndvi_trend(seed_value: str, periods: int = 8) -> list[float]:
    # Backward-compatible helper used by legacy endpoints.
    rng = random.Random(seed_value)
    base = rng.uniform(0.35, 0.75)
    trend = []
    for i in range(periods):
        seasonal = 0.08 * np.sin((i / max(periods - 1, 1)) * np.pi)
        noise = rng.uniform(-0.03, 0.03)
        trend.append(round(min(max(base + seasonal + noise, 0.05), 0.95), 3))
    return trend


def generate_mock_ndvi_raster(seed_value: str, width: int = 128, height: int = 128) -> np.ndarray:
    rng = np.random.default_rng(abs(hash(seed_value)) % (2**32))
    raster = rng.normal(loc=0.52, scale=0.18, size=(height, width))
    return np.clip(raster, 0.0, 1.0).astype(np.float32)


def latest_ndvi(trend: Sequence[float]) -> float:
    return float(trend[-1]) if trend else 0.0


async def fetch_ndvi_timeseries_planet(
    geojson_polygon: dict[str, Any],
    months: int = 6,
    max_cloud_cover: float = 0.2,
) -> list[dict[str, float | str]]:
    end_date = date.today()
    start_date = end_date - timedelta(days=30 * max(months, 3))

    item_type = os.getenv("PLANET_ITEM_TYPE", "PSScene")
    asset_type = os.getenv("PLANET_ASSET_TYPE", "ortho_analytic_4b_sr")
    scene_limit = int(os.getenv("PLANET_MAX_SCENES", "8"))
    red_idx = int(os.getenv("PLANET_RED_BAND_INDEX", "3"))
    nir_idx = int(os.getenv("PLANET_NIR_BAND_INDEX", "4"))

    scenes = await search_scenes(
        geojson_polygon=geojson_polygon,
        start_date=start_date,
        end_date=end_date,
        item_type=item_type,
        max_cloud_cover=max_cloud_cover,
        limit=scene_limit,
    )
    if not scenes:
        raise PlanetAPIError("No Planet scenes found for this polygon/date range")

    points: list[dict[str, float | str]] = []
    with tempfile.TemporaryDirectory(prefix="planet_ndvi_") as temp_dir:
        for scene in scenes:
            scene_id = scene.get("id")
            if not scene_id:
                continue

            acquired = scene.get("properties", {}).get("acquired", "")
            date_value = acquired[:10] if acquired else ""

            download_url = await activate_and_get_download_url(
                item_type=item_type,
                item_id=scene_id,
                asset_type=asset_type,
            )

            raster_path = os.path.join(temp_dir, f"{scene_id}.tif")
            await download_asset_to_file(download_url, raster_path)
            _, stats = compute_ndvi_from_raster(raster_path, red_band_index=red_idx, nir_band_index=nir_idx)
            points.append({"date": date_value, "value": stats.mean})

    points.sort(key=lambda p: str(p.get("date", "")))
    return points


def get_real_ndvi_series(geojson_polygon: dict, months: int = 6) -> list[dict[str, float | str]]:
    return asyncio.run(fetch_ndvi_timeseries_planet(geojson_polygon=geojson_polygon, months=months))
