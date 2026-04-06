import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.db import get_supabase
from app.models import UserRole
from app.schemas import AuthUser, NdviPoint, NdviSeriesResponse
from app.services.ndvi_service import fetch_ndvi_timeseries_planet
from app.utils.auth import get_current_user

router = APIRouter(prefix="/ndvi", tags=["ndvi"])


def _parse_geojson(raw):
    import json

    if raw is None:
        return {}
    if isinstance(raw, str):
        return json.loads(raw)
    return raw


def _compute_trend(values: list[float]) -> str:
    if len(values) < 2:
        return "stable"
    delta = values[-1] - values[0]
    if delta > 0.03:
        return "improving"
    if delta < -0.03:
        return "declining"
    return "stable"


@router.get("/{parcel_id}", response_model=NdviSeriesResponse)
async def get_ndvi_series(parcel_id: uuid.UUID, user: AuthUser = Depends(get_current_user)) -> NdviSeriesResponse:
    sb = get_supabase()
    parcel_resp = sb.table("parcels").select("*").eq("id", str(parcel_id)).limit(1).execute()
    if not parcel_resp.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parcel not found")

    parcel = parcel_resp.data[0]
    if user.role == UserRole.landowner and parcel.get("landowner_id") != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Parcel not assigned to this user")
    if user.role == UserRole.consultant and parcel.get("consultant_id") != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Parcel not managed by this consultant")

    boundary = _parse_geojson(parcel.get("boundary_geojson") or parcel.get("boundary"))
    if not boundary:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Parcel boundary missing")

    points = await fetch_ndvi_timeseries_planet(boundary, months=12)
    ndvi_array = [float(p["value"]) for p in points]
    mean = sum(ndvi_array) / max(len(ndvi_array), 1) if ndvi_array else 0.0
    variance = sum((x - mean) ** 2 for x in ndvi_array) / max(len(ndvi_array), 1) if ndvi_array else 0.0

    return NdviSeriesResponse(
        parcel_id=parcel_id,
        ndvi_array=ndvi_array,
        points=[NdviPoint(date=str(p["date"]), value=float(p["value"])) for p in points],
        trend=_compute_trend(ndvi_array),
        variance=round(float(variance), 6),
    )

