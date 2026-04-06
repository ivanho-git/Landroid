import random


def get_recent_rainfall_mm(seed_value: str) -> float:
    rng = random.Random(f"rain-{seed_value}")
    return round(rng.uniform(20.0, 220.0), 2)


def get_normal_rainfall_mm(seed_value: str) -> float:
    rng = random.Random(f"normal-rain-{seed_value}")
    return round(rng.uniform(80.0, 160.0), 2)

