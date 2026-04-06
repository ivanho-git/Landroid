import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from jose import jwt


def main() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(dotenv_path=env_path)

    base = "http://127.0.0.1:8000"
    secret = os.getenv("SUPABASE_JWT_SECRET")
    if not secret:
        raise RuntimeError("SUPABASE_JWT_SECRET is missing")

    users_resp = httpx.get(f"{base}/users", timeout=20.0)
    users_resp.raise_for_status()
    users = users_resp.json()
    consultant = next((u for u in users if u.get("role") == "consultant"), None)
    landowner = next((u for u in users if u.get("role") == "landowner"), None)
    if not consultant or not landowner:
        raise RuntimeError("Need at least one consultant and one landowner in users table")

    token = jwt.encode(
        {
            "sub": consultant["id"],
            "email": consultant.get("email", "consultant@example.com"),
            "role": "consultant",
        },
        secret,
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}

    parcel_payload = {
        "landowner_id": landowner["id"],
        "name": "Flow Check Parcel",
        "geojson": {
            "type": "Polygon",
            "coordinates": [
                [
                    [36.8219, -1.2921],
                    [36.8240, -1.2921],
                    [36.8240, -1.2940],
                    [36.8219, -1.2940],
                    [36.8219, -1.2921],
                ]
            ],
        },
    }

    create = httpx.post(f"{base}/parcels", headers=headers, json=parcel_payload, timeout=20.0)
    print("create", create.status_code, create.text)
    create.raise_for_status()
    parcel_id = create.json()["parcel_id"]

    assign = httpx.patch(
        f"{base}/parcels/{parcel_id}/assign",
        headers=headers,
        json={"landowner_id": landowner["id"]},
        timeout=20.0,
    )
    print("assign", assign.status_code, assign.text)
    assign.raise_for_status()

    file_upload = httpx.post(
        f"{base}/parcels/{parcel_id}/files",
        headers=headers,
        json={"type": "ndvi", "file_url": "https://example.com/ndvi.tif"},
        timeout=20.0,
    )
    print("files", file_upload.status_code, file_upload.text)
    file_upload.raise_for_status()

    layers = httpx.get(f"{base}/parcels/{parcel_id}/map-layers", headers=headers, timeout=20.0)
    print("map-layers", layers.status_code, layers.text)
    layers.raise_for_status()

    health = httpx.post(f"{base}/ai/land-health/{parcel_id}", headers=headers, timeout=30.0)
    print("land-health", health.status_code, health.text)
    health.raise_for_status()

    zones = httpx.post(f"{base}/ai/plant-zones/{parcel_id}", headers=headers, timeout=30.0)
    print("plant-zones", zones.status_code, zones.text)
    zones.raise_for_status()


if __name__ == "__main__":
    main()

