import json
from typing import Any

from shapely.geometry import LineString, Polygon, mapping, shape


def normalize_geojson_to_polygon(geojson_input: dict[str, Any]) -> dict[str, Any]:
    geometry = geojson_input
    if geojson_input.get("type") == "FeatureCollection":
        features = geojson_input.get("features", [])
        if not features:
            raise ValueError("FeatureCollection has no features")
        geometry = features[0].get("geometry") or {}
    elif geojson_input.get("type") == "Feature":
        geometry = geojson_input.get("geometry") or {}

    if geometry.get("type") == "LineString":
        coords = geometry.get("coordinates", [])
        if len(coords) < 4 or coords[0] != coords[-1]:
            raise ValueError("LineString must be closed to convert into Polygon")
        geometry = mapping(Polygon(coords))

    if geometry.get("type") != "Polygon":
        raise ValueError("Supported boundary formats are Polygon, Feature(Polygon), FeatureCollection(Polygon), or closed LineString")

    polygon = shape(geometry)
    if polygon.geom_type != "Polygon" or not polygon.is_valid:
        raise ValueError("Invalid polygon geometry")

    return mapping(polygon)


def geojson_polygon_to_wkt(geojson_polygon: dict[str, Any]) -> str:
    normalized = normalize_geojson_to_polygon(geojson_polygon)
    polygon = shape(normalized)
    return polygon.wkt


def loads_geojson_string(value: str) -> dict[str, Any]:
    return json.loads(value)

