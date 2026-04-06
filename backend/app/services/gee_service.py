from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Any

import json
from pathlib import Path

from dotenv import load_dotenv

try:
    import ee
except Exception:  # pragma: no cover
    ee = None

env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)


def initialize_ee() -> None:
    if ee is None:
        raise RuntimeError("earthengine-api is not installed")

    already_initialized = False
    try:
        already_initialized = bool(ee.data.is_initialized())
    except Exception:
        already_initialized = bool(getattr(ee.data, "_initialized", False))

    if already_initialized:
        return

    service_account = os.getenv("GEE_SERVICE_ACCOUNT")
    credentials_value = os.getenv("GEE_CREDENTIALS_JSON")
    if service_account and credentials_value:
        cleaned = credentials_value.strip()
        if (cleaned.startswith("'") and cleaned.endswith("'")) or (cleaned.startswith('"') and cleaned.endswith('"')):
            cleaned = cleaned[1:-1]

        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            # Fallback: treat value as a filesystem path.
            credentials = ee.ServiceAccountCredentials(service_account, cleaned)
            ee.Initialize(credentials)
            return

        credentials = ee.ServiceAccountCredentials(service_account, key_data=json.dumps(parsed))
        ee.Initialize(credentials)
        return

    # Fallback to local auth token if available.
    ee.Initialize()


def _extract_geometry(geojson_input: dict[str, Any]) -> dict[str, Any]:
    geometry = geojson_input
    if geojson_input.get("type") == "FeatureCollection":
        features = geojson_input.get("features", [])
        if not features:
            raise ValueError("FeatureCollection has no features")
        geometry = features[0].get("geometry") or {}
    elif geojson_input.get("type") == "Feature":
        geometry = geojson_input.get("geometry") or {}

    if geometry.get("type") != "Polygon":
        raise ValueError("Google Earth Engine NDVI requires Polygon geometry")
    return geometry


def fetch_ndvi_timeseries(geojson_polygon: dict[str, Any], months: int = 12) -> list[dict[str, float | str]]:
    initialize_ee()
    geom = _extract_geometry(geojson_polygon)
    region = ee.Geometry.Polygon(geom["coordinates"])

    end_date = date.today()
    start_date = end_date - timedelta(days=30 * max(months, 3))

    collection = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(region)
        .filterDate(start_date.isoformat(), end_date.isoformat())
        .filter(ee.Filter.lte("CLOUDY_PIXEL_PERCENTAGE", 35))
    )

    def add_ndvi(image: ee.Image) -> ee.Image:
        ndvi = image.normalizedDifference(["B8", "B4"]).rename("ndvi")
        return image.addBands(ndvi)

    ndvi_collection = collection.map(add_ndvi)

    def to_feature(image: ee.Image) -> ee.Feature:
        stats = image.select("ndvi").reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=region,
            scale=10,
            bestEffort=True,
            maxPixels=1_000_000_000,
        )
        ndvi = ee.Number(stats.get("ndvi"))
        return ee.Feature(
            None,
            {
                "date": ee.Date(image.get("system:time_start")).format("YYYY-MM-dd"),
                "ndvi": ndvi,
            },
        )

    features = ndvi_collection.map(to_feature).filter(ee.Filter.notNull(["ndvi"]))
    rows = features.getInfo().get("features", [])

    points: list[dict[str, float | str]] = []
    for row in rows:
        props = row.get("properties", {})
        points.append({"date": props.get("date"), "value": round(float(props.get("ndvi", 0.0)), 4)})

    points.sort(key=lambda x: str(x.get("date")))
    return points

