import os
from pathlib import Path

import httpx
from dotenv import load_dotenv
from jose import jwt


def main() -> None:
    load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env")
    base = "http://127.0.0.1:8000"

    users = httpx.get(f"{base}/users", timeout=20.0).json()
    user = next((u for u in users if u.get("role") in {"consultant", "admin"}), None)
    print("have_consultant_or_admin", bool(user))
    if not user:
        return

    token = jwt.encode(
        {
            "sub": user["id"],
            "email": user.get("email", "consultant@example.com"),
            "role": user.get("role", "consultant"),
        },
        os.getenv("SUPABASE_JWT_SECRET"),
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}

    parcels_resp = httpx.get(f"{base}/parcels", headers=headers, timeout=30.0)
    items = parcels_resp.json().get("items", []) if parcels_resp.status_code == 200 else []
    print("parcel_count", len(items))
    if not items:
        return

    analyze = httpx.post(f"{base}/ai/analyze/{items[0]['id']}", headers=headers, timeout=90.0)
    print("analyze_status", analyze.status_code)
    print(analyze.text[:800])


if __name__ == "__main__":
    main()

