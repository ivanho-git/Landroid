from __future__ import annotations

import numpy as np


def compute_land_value(
    ndvi_series: list[float],
    soil_ph: float,
    soil_organic_carbon: float,
    rainfall_series: list[float],
) -> dict[str, str | float]:
    ndvi = np.array(ndvi_series, dtype=np.float32)
    rain = np.array(rainfall_series, dtype=np.float32)

    ndvi_mean = float(np.mean(ndvi)) if ndvi.size else 0.0
    ndvi_variance = float(np.var(ndvi)) if ndvi.size else 1.0
    ndvi_trend = float(ndvi[-1] - ndvi[0]) if ndvi.size > 1 else 0.0

    productivity = max(0.0, min(100.0, ndvi_mean * 100.0))
    stability = max(0.0, min(100.0, 100.0 - (ndvi_variance * 400.0)))
    trend_score = max(0.0, min(100.0, 50.0 + ndvi_trend * 250.0))

    ph_score = max(0.0, 100.0 - abs(soil_ph - 6.5) * 35.0)
    soil_score = (ph_score * 0.65) + (max(0.0, min(100.0, soil_organic_carbon * 35.0)) * 0.35)

    rain_std = float(np.std(rain)) if rain.size else 100.0
    rain_consistency = max(0.0, min(100.0, 100.0 - rain_std))

    total = (
        productivity * 0.35
        + stability * 0.2
        + trend_score * 0.15
        + soil_score * 0.15
        + rain_consistency * 0.15
    )
    score = round(max(0.0, min(100.0, total)), 2)

    if score >= 70:
        category = "high value"
    elif score >= 45:
        category = "moderate"
    else:
        category = "low"

    explanation = (
        f"Productivity={productivity:.1f}, Stability={stability:.1f}, Trend={trend_score:.1f}, "
        f"Soil={soil_score:.1f}, RainConsistency={rain_consistency:.1f}"
    )

    return {"score": score, "category": category, "explanation": explanation}

