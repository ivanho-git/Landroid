import os
import uuid

import httpx
from dotenv import load_dotenv
from jose import jwt


def main() -> None:
    load_dotenv()
    secret = os.getenv("SUPABASE_JWT_SECRET")
    if not secret:
        raise RuntimeError("SUPABASE_JWT_SECRET is not set")

    token = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "email": "dev-consultant@example.com",
            "role": "consultant",
        },
        secret,
        algorithm="HS256",
    )

    headers = {"Authorization": f"Bearer {token}"}
    base_url = "http://127.0.0.1:8000"

    health = httpx.get(f"{base_url}/health", timeout=10.0)
    print("health", health.status_code, health.text)

    parcels = httpx.get(f"{base_url}/parcels", headers=headers, timeout=20.0)
    print("parcels", parcels.status_code, parcels.text)

    if parcels.status_code != 200:
        return

    payload = parcels.json()
    items = payload.get("items", []) if isinstance(payload, dict) else []
    if not items:
        print("No parcels found; skipping AI endpoint checks")
        return

    parcel_id = items[0]["id"]

    land_health = httpx.post(f"{base_url}/ai/land-health/{parcel_id}", headers=headers, timeout=25.0)
    print("land-health", land_health.status_code, land_health.text)

    plant_zones = httpx.post(f"{base_url}/ai/plant-zones/{parcel_id}", headers=headers, timeout=25.0)
    print("plant-zones", plant_zones.status_code, plant_zones.text)


if __name__ == "__main__":
    main()

