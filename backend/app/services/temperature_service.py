import random


def get_temperature_celsius(seed_value: str) -> float:
    rng = random.Random(f"temp-{seed_value}")
    return round(rng.uniform(14.0, 38.0), 2)

