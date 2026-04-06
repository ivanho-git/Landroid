import numpy as np

from app.ai.land_health import compute_health_score, status_from_score
from app.ai.plant_zones import classify_ndvi_array
from app.utils.geo import normalize_geojson_to_polygon


def test_health_score_bounds() -> None:
    score = compute_health_score(80, 70, 60, 50)
    assert 0 <= score <= 100
    assert status_from_score(score) in {"Healthy", "Moderate", "At Risk"}


def test_health_status_thresholds() -> None:
    assert status_from_score(75) == "Healthy"
    assert status_from_score(74.99) == "Moderate"
    assert status_from_score(50) == "Moderate"
    assert status_from_score(49.99) == "At Risk"


def test_zone_classification_totals_near_100() -> None:
    arr = np.array([[0.1, 0.3], [0.5, 0.8]], dtype=np.float32)
    zones = classify_ndvi_array(arr)
    assert round(sum(zones.values()), 2) == 100.0


def test_feature_collection_linestring_can_be_normalized_to_polygon() -> None:
    raw = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[83.0, 10.0], [83.1, 10.0], [83.1, 10.1], [83.0, 10.0]],
                },
            }
        ],
    }
    normalized = normalize_geojson_to_polygon(raw)
    assert normalized["type"] == "Polygon"
    assert normalized["coordinates"][0][0] == normalized["coordinates"][0][-1]


