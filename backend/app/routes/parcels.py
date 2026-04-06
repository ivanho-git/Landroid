import logging
import uuid
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.db import get_supabase
from app.models import UserRole
from app.schemas import (
    AuthUser,
    ParcelAssignRequest,
    ParcelAssignResponse,
    ParcelCreate,
    ParcelCreateResponse,
    ParcelFileCreate,
    ParcelFileOut,
    ParcelFilesResponse,
    ParcelListItem,
    ParcelListResponse,
    ParcelMapLayersResponse,
    ParcelOut,
    TriggerApisResponse,
)
from app.services.ndvi_service import get_ndvi_trend, latest_ndvi
from app.services.soil_service import fetch_soil_metrics
from app.services.weather_service import fetch_weather_timeseries
from app.utils.auth import get_current_user
from app.utils.geo import geojson_polygon_to_wkt, normalize_geojson_to_polygon

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/parcels", tags=["parcels"])


def parse_geojson(val):
    """Parse GeoJSON from various formats."""
    if val is None:
        return {"type": "Polygon", "coordinates": []}
    if isinstance(val, dict):
        return val
    if isinstance(val, str):
        try:
            return json.loads(val)
        except:
            return {"type": "Polygon", "coordinates": []}
    return {"type": "Polygon", "coordinates": []}


def get_area(row):
    """Get area from various column names."""
    return row.get("area_sqm") or row.get("area_sq_meters") or row.get("area") or 0


def _parse_centroid(row: dict[str, Any]) -> tuple[float, float]:
    centroid = parse_geojson(row.get("centroid_geojson") or row.get("centroid"))
    coordinates = centroid.get("coordinates", [0, 0])
    lon = float(coordinates[0]) if len(coordinates) > 0 else 0.0
    lat = float(coordinates[1]) if len(coordinates) > 1 else 0.0
    return lat, lon


def _ensure_parcel_access(row: dict[str, Any], user: AuthUser) -> None:
    if user.role == UserRole.landowner and row.get("landowner_id") != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Parcel not assigned to this user")


def _fetch_parcel_or_404(parcel_id: uuid.UUID) -> dict[str, Any]:
    sb = get_supabase()
    response = sb.table("parcels").select("*").eq("id", str(parcel_id)).limit(1).execute()
    if not response.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parcel not found")
    return response.data[0]


def _normalize_parcel_file_record(record: dict[str, Any]) -> ParcelFileOut:
    raw_type = record.get("type") or record.get("file_type")
    raw_url = record.get("file_url") or record.get("url")
    if not raw_type or not raw_url:
        raise ValueError("Parcel file record missing required fields")
    return ParcelFileOut(
        id=record["id"],
        parcel_id=record.get("parcel_id") or record.get("parcel"),
        type=raw_type,
        file_url=raw_url,
        created_at=record.get("created_at"),
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ParcelCreateResponse)
async def create_parcel(
    payload: ParcelCreate,
    user: AuthUser = Depends(get_current_user),
) -> ParcelCreateResponse:
    if user.role != UserRole.consultant:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only consultants can create parcels")

    try:
        normalized_geojson = normalize_geojson_to_polygon(payload.geojson)
        geojson_polygon_to_wkt(normalized_geojson)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    parcel_id = str(uuid.uuid4())
    
    # Calculate area (shoelace formula)
    coords = normalized_geojson.get("coordinates", [[]])[0]
    area_sq_meters = 0.0
    if len(coords) >= 3:
        n = len(coords)
        area = 0.0
        for i in range(n - 1):
            area += coords[i][0] * coords[i + 1][1]
            area -= coords[i + 1][0] * coords[i][1]
        area = abs(area) / 2.0
        area_sq_meters = area * (111320 ** 2)

    # Calculate centroid
    centroid_lon, centroid_lat = 0, 0
    if coords:
        centroid_lon = sum(c[0] for c in coords) / len(coords)
        centroid_lat = sum(c[1] for c in coords) / len(coords)

    try:
        sb = get_supabase()
        new_parcel = {
            "id": parcel_id,
            "name": payload.name or f"Parcel {parcel_id[:8]}",
            "consultant_id": str(user.id),
            "landowner_id": str(payload.landowner_id),
            "boundary_geojson": normalized_geojson,
            "centroid_geojson": {"type": "Point", "coordinates": [centroid_lon, centroid_lat]},
            "bbox_geojson": normalized_geojson,
            "area_sqm": area_sq_meters,
        }
        sb.table("parcels").insert(new_parcel).execute()
        logger.info("Parcel created", extra={"parcel_id": parcel_id})
        return ParcelCreateResponse(parcel_id=uuid.UUID(parcel_id))
    except Exception as exc:
        logger.exception("Parcel creation failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.get("", response_model=ParcelListResponse)
async def list_parcels(
    user: AuthUser = Depends(get_current_user),
) -> ParcelListResponse:
    try:
        sb = get_supabase()
        # Select all columns to handle different schemas
        if user.role == UserRole.consultant:
            response = (
                sb.table("parcels")
                .select("*")
                .eq("consultant_id", str(user.id))
                .order("created_at", desc=True)
                .execute()
            )
        else:
            response = sb.table("parcels").select("*").eq("landowner_id", str(user.id)).order("created_at", desc=True).execute()
        
        items = []
        for row in response.data:
            items.append(ParcelListItem(
                id=row["id"],
                consultant_id=row.get("consultant_id"),
                landowner_id=row.get("landowner_id"),
                area_sq_meters=get_area(row),
                created_at=row.get("created_at"),
            ))
        return ParcelListResponse(count=len(items), items=items)
    except Exception as exc:
        logger.exception("Parcel listing failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.get("/{parcel_id}", response_model=ParcelOut)
async def get_parcel(
    parcel_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
) -> ParcelOut:
    try:
        row = _fetch_parcel_or_404(parcel_id)
        _ensure_parcel_access(row, user)
        
        # Handle multiple possible column names
        boundary = parse_geojson(row.get("boundary_geojson") or row.get("boundary"))
        centroid = parse_geojson(row.get("centroid_geojson") or row.get("centroid"))
        bbox = parse_geojson(row.get("bbox_geojson") or row.get("bbox"))
        
        return ParcelOut(
            id=row["id"],
            consultant_id=row.get("consultant_id"),
            landowner_id=row.get("landowner_id"),
            boundary_geojson=boundary,
            centroid_geojson=centroid,
            bbox_geojson=bbox,
            area_sq_meters=get_area(row),
            created_at=row.get("created_at"),
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Parcel fetch failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.patch("/{parcel_id}/assign", response_model=ParcelAssignResponse)
async def assign_parcel(
    parcel_id: uuid.UUID,
    payload: ParcelAssignRequest,
    user: AuthUser = Depends(get_current_user),
) -> ParcelAssignResponse:
    if user.role != UserRole.consultant:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only consultants can assign parcels")

    try:
        row = _fetch_parcel_or_404(parcel_id)
        if row.get("consultant_id") != str(user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only assign your own parcels")

        sb = get_supabase()
        sb.table("parcels").update({"landowner_id": str(payload.landowner_id)}).eq("id", str(parcel_id)).execute()
        return ParcelAssignResponse(parcel_id=parcel_id, landowner_id=payload.landowner_id)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Parcel assignment failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.post("/{parcel_id}/files", response_model=ParcelFileOut, status_code=status.HTTP_201_CREATED)
async def add_parcel_file(
    parcel_id: uuid.UUID,
    payload: ParcelFileCreate,
    user: AuthUser = Depends(get_current_user),
) -> ParcelFileOut:
    if user.role != UserRole.consultant:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only consultants can upload parcel files")

    try:
        row = _fetch_parcel_or_404(parcel_id)
        if row.get("consultant_id") != str(user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only upload files to your own parcels")

        sb = get_supabase()
        candidate_payloads = [
            {
                "id": str(uuid.uuid4()),
                "parcel_id": str(parcel_id),
                "type": payload.type.value,
                "file_url": payload.file_url,
            },
            {
                "id": str(uuid.uuid4()),
                "parcel_id": str(parcel_id),
                "file_type": payload.type.value,
                "file_url": payload.file_url,
            },
            {
                "id": str(uuid.uuid4()),
                "parcel_id": str(parcel_id),
                "file_type": payload.type.value,
                "url": payload.file_url,
            },
        ]

        insert_error: Exception | None = None
        for candidate in candidate_payloads:
            try:
                response = sb.table("parcel_files").insert(candidate).execute()
                result = response.data[0]
                return _normalize_parcel_file_record(result)
            except Exception as exc:
                insert_error = exc
                continue

        raise RuntimeError(str(insert_error) if insert_error else "Failed to insert parcel file")
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Parcel file upload failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.get("/{parcel_id}/files", response_model=ParcelFilesResponse)
async def list_parcel_files(
    parcel_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
) -> ParcelFilesResponse:
    try:
        row = _fetch_parcel_or_404(parcel_id)
        _ensure_parcel_access(row, user)

        sb = get_supabase()
        response = sb.table("parcel_files").select("*").eq("parcel_id", str(parcel_id)).execute()
        items = []
        for record in response.data:
            try:
                items.append(_normalize_parcel_file_record(record))
            except ValueError:
                continue
        return ParcelFilesResponse(count=len(items), items=items)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Parcel file list failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.get("/{parcel_id}/map-layers", response_model=ParcelMapLayersResponse)
async def get_map_layers(
    parcel_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
) -> ParcelMapLayersResponse:
    try:
        row = _fetch_parcel_or_404(parcel_id)
        _ensure_parcel_access(row, user)

        sb = get_supabase()
        files_response = sb.table("parcel_files").select("*").eq("parcel_id", str(parcel_id)).execute()
        file_lookup = {}
        for item in files_response.data:
            key = item.get("type") or item.get("file_type")
            url = item.get("file_url") or item.get("url")
            if key and url:
                file_lookup[key] = url

        layers = [
            {
                "key": "boundary",
                "label": "Boundary",
                "enabled": True,
                "layer_type": "geojson",
                "source_url": None,
            },
            {
                "key": "orthomosaic",
                "label": "Orthomosaic",
                "enabled": bool(file_lookup.get("orthomosaic")),
                "layer_type": "cog",
                "source_url": file_lookup.get("orthomosaic"),
            },
            {
                "key": "ndvi",
                "label": "NDVI",
                "enabled": bool(file_lookup.get("ndvi")),
                "layer_type": "cog",
                "source_url": file_lookup.get("ndvi"),
            },
            {
                "key": "dem",
                "label": "Elevation (DEM)",
                "enabled": bool(file_lookup.get("dem")),
                "layer_type": "cog",
                "source_url": file_lookup.get("dem"),
            },
        ]

        return ParcelMapLayersResponse(
            parcel_id=parcel_id,
            boundary_geojson=parse_geojson(row.get("boundary_geojson") or row.get("boundary")),
            layers=layers,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Map layer fetch failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.post("/{parcel_id}/trigger-apis", response_model=TriggerApisResponse)
async def trigger_external_signals(
    parcel_id: uuid.UUID,
    user: AuthUser = Depends(get_current_user),
) -> TriggerApisResponse:
    if user.role != UserRole.consultant:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only consultants can trigger API signals")

    try:
        row = _fetch_parcel_or_404(parcel_id)
        if row.get("consultant_id") != str(user.id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only trigger APIs for your own parcels")

        lat, lon = _parse_centroid(row)
        seed = f"{parcel_id}:{lat}:{lon}"
        ndvi_trend = get_ndvi_trend(seed)
        weather = await fetch_weather_timeseries(lat, lon, days=180)
        rainfall_series = weather.get("rainfall", [])
        temperature_series = weather.get("temperature", [])
        current_rain = float(sum(rainfall_series[-7:])) if rainfall_series else 0.0
        normal_rain = float(sum(rainfall_series) / max(len(rainfall_series), 1) * 7.0) if rainfall_series else 0.0
        current_temp = float(sum(temperature_series[-7:]) / max(len(temperature_series[-7:]), 1)) if temperature_series else 0.0
        soil = await fetch_soil_metrics(lat, lon)
        signals = {
            "soil": soil,
            "rainfall": {
                "current_mm": round(current_rain, 2),
                "normal_mm": round(normal_rain, 2),
            },
            "temperature": {"current_c": round(current_temp, 2)},
            "ndvi": {
                "current": latest_ndvi(ndvi_trend),
                "trend": ndvi_trend,
            },
        }

        return TriggerApisResponse(
            parcel_id=parcel_id,
            centroid={"lat": lat, "lon": lon},
            signals=signals,
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Signal trigger failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


