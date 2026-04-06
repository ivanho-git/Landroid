def normalize_ndvi(value: float) -> float:
    return max(0.0, min(100.0, value * 100.0))


def normalize_rainfall(actual_mm: float, normal_mm: float) -> float:
    if normal_mm <= 0:
        return 50.0
    ratio = actual_mm / normal_mm
    if ratio <= 0.5:
        return 25.0 * ratio / 0.5
    if ratio <= 1.2:
        return 60.0 + (ratio - 0.5) * (40.0 / 0.7)
    if ratio <= 1.8:
        return 100.0 - (ratio - 1.2) * (45.0 / 0.6)
    return 55.0


def normalize_soil(ph: float, organic_carbon: float) -> float:
    ph_score = max(0.0, 100.0 - abs(ph - 6.5) * 40.0)
    carbon_score = max(0.0, min(100.0, (organic_carbon / 2.5) * 100.0))
    return (ph_score * 0.6) + (carbon_score * 0.4)


def normalize_temperature(celsius: float) -> float:
    optimal = 26.0
    diff = abs(celsius - optimal)
    return max(0.0, 100.0 - diff * 6.0)


def compute_health_score(ndvi: float, rainfall: float, soil: float, temperature: float) -> float:
    score = (ndvi * 0.4) + (rainfall * 0.3) + (soil * 0.2) + (temperature * 0.1)
    return round(max(0.0, min(100.0, score)), 2)


def status_from_score(score: float) -> str:
    if score >= 75:
        return "Healthy"
    if score >= 50:
        return "Moderate"
    return "At Risk"


def confidence_from_inputs(ndvi_trend: list[float], rainfall_mm: float, normal_rainfall_mm: float) -> float:
    if len(ndvi_trend) < 2:
        ndvi_stability = 0.6
    else:
        avg_change = sum(abs(ndvi_trend[i] - ndvi_trend[i - 1]) for i in range(1, len(ndvi_trend))) / (len(ndvi_trend) - 1)
        ndvi_stability = max(0.3, 1.0 - avg_change)

    rainfall_confidence = 1.0 - min(abs(rainfall_mm - normal_rainfall_mm) / max(normal_rainfall_mm, 1.0), 1.0) * 0.4
    confidence = (ndvi_stability * 0.7) + (rainfall_confidence * 0.3)
    return round(max(0.5, min(0.99, confidence)), 2)

