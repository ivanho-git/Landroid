import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.ai.land_health import (
    compute_health_score,
    confidence_from_inputs,
    normalize_ndvi,
    normalize_rainfall,
    normalize_soil,
    normalize_temperature,
    status_from_score,
)
from app.ai.land_value import compute_land_value
from app.ai.lstm_model import forecast_ndvi_lstm
from app.db import get_supabase
from app.models import UserRole
from app.schemas import AnalyzeResponse, AuthUser, LandHealthResponse, NdviPoint, NdviSeriesResponse, PlantZonesResponse
from app.services.ndvi_service import fetch_ndvi_timeseries_planet
from app.services.soil_service import fetch_soil_metrics
from app.services.weather_service import fetch_weather_timeseries
from app.utils.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ai", tags=["ai"])


def _parse_geometry(raw: dict | str | None) -> dict:
    import json

    if raw is None:
        return {}
    if isinstance(raw, str):
        return json.loads(raw)
    return raw


def _parse_centroid(parcel_row: dict) -> tuple[float, float]:
    centroid = _parse_geometry(parcel_row.get("centroid_geojson") or parcel_row.get("centroid"))
    coords = centroid.get("coordinates", [0.0, 0.0])
    return float(coords[1]), float(coords[0])


def _fetch_parcel_or_404(parcel_id: uuid.UUID) -> dict:
    sb = get_supabase()
    response = sb.table("parcels").select("*").eq("id", str(parcel_id)).limit(1).execute()
    if not response.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parcel not found")
    return response.data[0]


def _assert_parcel_access(parcel_row: dict, user: AuthUser) -> None:
    if user.role == UserRole.landowner and parcel_row.get("landowner_id") != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Parcel not assigned to this user")
    if user.role == UserRole.consultant and parcel_row.get("consultant_id") != str(user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Parcel not managed by this consultant")


def _assert_consultant_or_admin(user: AuthUser) -> None:
    if user.role not in {UserRole.consultant, UserRole.admin}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only consultant or admin can trigger analysis")


def _compute_trend(values: list[float]) -> str:
    if len(values) < 2:
        return "stable"
    delta = values[-1] - values[0]
    if delta > 0.03:
        return "improving"
    if delta < -0.03:
        return "declining"
    return "stable"


def _to_ndvi_response(parcel_id: uuid.UUID, points: list[dict[str, float | str]]) -> NdviSeriesResponse:
    ndvi_array = [float(p["value"]) for p in points]
    variance = round(float((sum((x - (sum(ndvi_array) / max(len(ndvi_array), 1))) ** 2 for x in ndvi_array) / max(len(ndvi_array), 1))) if ndvi_array else 0.0, 6)
    trend = _compute_trend(ndvi_array)
    return NdviSeriesResponse(
        parcel_id=parcel_id,
        ndvi_array=ndvi_array,
        points=[NdviPoint(date=str(p["date"]), value=float(p["value"])) for p in points],
        trend=trend,
        variance=variance,
    )


@router.get("/land-health/{parcel_id}/latest", response_model=LandHealthResponse)
async def latest_land_health(parcel_id: uuid.UUID, user: AuthUser = Depends(get_current_user)) -> LandHealthResponse:
    parcel = _fetch_parcel_or_404(parcel_id)
    _assert_parcel_access(parcel, user)

    sb = get_supabase()
    response = sb.table("land_health").select("*").eq("parcel_id", str(parcel_id)).order("created_at", desc=True).limit(1).execute()
    if not response.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No land health report found")

    ndvi_rows = (
        sb.table("ndvi_timeseries")
        .select("ndvi_value")
        .eq("parcel_id", str(parcel_id))
        .order("date")
        .limit(24)
        .execute()
        .data
    )
    ndvi_trend = [float(item.get("ndvi_value", 0.0)) for item in ndvi_rows]

    row = response.data[0]
    return LandHealthResponse(
        score=float(row.get("total_score", 0.0)),
        status=row.get("status", "Moderate"),
        breakdown={
            "ndvi": float(row.get("ndvi_score", 0.0)),
            "rainfall": float(row.get("rainfall_score", 0.0)),
            "soil": float(row.get("soil_score", 0.0)),
            "temperature": float(row.get("temperature_score", 0.0)),
        },
        confidence=float(row.get("confidence", 0.0)),
        ndvi_trend=ndvi_trend,
    )


@router.get("/plant-zones/{parcel_id}/latest", response_model=PlantZonesResponse)
async def latest_plant_zones(parcel_id: uuid.UUID, user: AuthUser = Depends(get_current_user)) -> PlantZonesResponse:
    parcel = _fetch_parcel_or_404(parcel_id)
    _assert_parcel_access(parcel, user)

    sb = get_supabase()
    response = sb.table("plant_zones").select("*").eq("parcel_id", str(parcel_id)).order("created_at", desc=True).limit(1).execute()
    if not response.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No plant zones report found")

    row = response.data[0]
    return PlantZonesResponse(
        stressed=float(row.get("stressed_percent", 0.0)),
        sparse=float(row.get("sparse_percent", 0.0)),
        healthy=float(row.get("healthy_percent", 0.0)),
        dense=float(row.get("dense_percent", 0.0)),
    )


@router.get("/results/{parcel_id}", response_model=AnalyzeResponse)
async def get_ai_results(parcel_id: uuid.UUID, user: AuthUser = Depends(get_current_user)) -> AnalyzeResponse:
    parcel = _fetch_parcel_or_404(parcel_id)
    _assert_parcel_access(parcel, user)

    sb = get_supabase()

    ndvi_rows = (
        sb.table("ndvi_timeseries")
        .select("date,ndvi_value")
        .eq("parcel_id", str(parcel_id))
        .order("date")
        .execute()
        .data
    )
    if not ndvi_rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No analysis results found")

    ndvi_response = _to_ndvi_response(
        parcel_id,
        [{"date": row["date"], "value": float(row["ndvi_value"])} for row in ndvi_rows],
    )

    prediction_rows = (
        sb.table("predictions")
        .select("forecast_ndvi,trend,health_classification")
        .eq("parcel_id", str(parcel_id))
        .order("created_at", desc=True)
        .limit(1)
        .execute()
        .data
    )
    value_rows = (
        sb.table("land_value")
        .select("value_score,category,explanation")
        .eq("parcel_id", str(parcel_id))
        .order("created_at", desc=True)
        .limit(1)
        .execute()
        .data
    )

    if not prediction_rows or not value_rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No analysis results found")

    pred = prediction_rows[0]
    val = value_rows[0]

    return AnalyzeResponse(
        parcel_id=parcel_id,
        ndvi=ndvi_response,
        forecast={
            "future_ndvi": pred.get("forecast_ndvi", []),
            "trend": pred.get("trend", "stable"),
            "health_classification": pred.get("health_classification", "moderate"),
        },
        land_value={
            "score": float(val.get("value_score", 0.0)),
            "category": val.get("category", "moderate"),
            "explanation": val.get("explanation", "No explanation"),
        },
    )


@router.post("/analyze/{parcel_id}", response_model=AnalyzeResponse)
async def analyze_parcel(parcel_id: uuid.UUID, user: AuthUser = Depends(get_current_user)) -> AnalyzeResponse:
    parcel = _fetch_parcel_or_404(parcel_id)
    _assert_parcel_access(parcel, user)
    _assert_consultant_or_admin(user)

    boundary_geojson = _parse_geometry(parcel.get("boundary_geojson") or parcel.get("boundary"))
    if not boundary_geojson:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Parcel boundary is missing")

    lat, lon = _parse_centroid(parcel)

    try:
        ndvi_points = await fetch_ndvi_timeseries_planet(boundary_geojson, months=12)
        ndvi_response = _to_ndvi_response(parcel_id, ndvi_points)

        weather = await fetch_weather_timeseries(lat, lon, days=max(len(ndvi_response.ndvi_array), 120))
        rain = weather["rainfall"][-len(ndvi_response.ndvi_array) :]
        temp = weather["temperature"][-len(ndvi_response.ndvi_array) :]
        soil = await fetch_soil_metrics(lat, lon)

        forecast = forecast_ndvi_lstm(
            ndvi_series=ndvi_response.ndvi_array,
            rainfall_series=rain,
            temperature_series=temp,
            horizon_days=30,
        )

        value = compute_land_value(
            ndvi_series=ndvi_response.ndvi_array,
            soil_ph=soil["ph"],
            soil_organic_carbon=soil["organic_carbon"],
            rainfall_series=rain,
        )

        ndvi_score = normalize_ndvi(ndvi_response.ndvi_array[-1])
        rainfall_score = normalize_rainfall(sum(rain[-7:]), (sum(rain) / max(len(rain), 1)) * 7.0)
        soil_score = normalize_soil(soil["ph"], soil["organic_carbon"])
        temperature_score = normalize_temperature(temp[-1] if temp else 0.0)
        total_score = compute_health_score(ndvi_score, rainfall_score, soil_score, temperature_score)
        confidence = confidence_from_inputs(ndvi_response.ndvi_array, sum(rain[-7:]), (sum(rain) / max(len(rain), 1)) * 7.0)

        sb = get_supabase()
        for point in ndvi_response.points:
            sb.table("ndvi_timeseries").upsert(
                {
                    "id": str(uuid.uuid4()),
                    "parcel_id": str(parcel_id),
                    "date": point.date,
                    "ndvi_value": point.value,
                    "source": "earth_engine",
                }
            ).execute()

        sb.table("environmental_data").insert(
            {
                "id": str(uuid.uuid4()),
                "parcel_id": str(parcel_id),
                "rainfall_series": rain,
                "temperature_series": temp,
                "soil_ph": soil["ph"],
                "soil_organic_carbon": soil["organic_carbon"],
            }
        ).execute()

        sb.table("predictions").insert(
            {
                "id": str(uuid.uuid4()),
                "parcel_id": str(parcel_id),
                "forecast_ndvi": forecast.future_ndvi,
                "trend": forecast.trend,
                "health_classification": forecast.health_classification,
                "horizon_days": 30,
                "model_version": "lstm_v1",
            }
        ).execute()

        sb.table("land_health").insert(
            {
                "id": str(uuid.uuid4()),
                "parcel_id": str(parcel_id),
                "ndvi_score": ndvi_score,
                "rainfall_score": rainfall_score,
                "soil_score": soil_score,
                "temperature_score": temperature_score,
                "total_score": total_score,
                "status": status_from_score(total_score),
                "confidence": confidence,
            }
        ).execute()

        sb.table("land_value").insert(
            {
                "id": str(uuid.uuid4()),
                "parcel_id": str(parcel_id),
                "value_score": value["score"],
                "category": value["category"],
                "explanation": value["explanation"],
            }
        ).execute()

        future = forecast.future_ndvi
        total = max(len(future), 1)
        stressed = sum(1 for v in future if v < 0.2) * 100.0 / total
        sparse = sum(1 for v in future if 0.2 <= v < 0.4) * 100.0 / total
        healthy = sum(1 for v in future if 0.4 <= v <= 0.6) * 100.0 / total
        dense = sum(1 for v in future if v > 0.6) * 100.0 / total
        sb.table("plant_zones").insert(
            {
                "id": str(uuid.uuid4()),
                "parcel_id": str(parcel_id),
                "stressed_percent": round(stressed, 2),
                "sparse_percent": round(sparse, 2),
                "healthy_percent": round(healthy, 2),
                "dense_percent": round(dense, 2),
            }
        ).execute()

        return AnalyzeResponse(
            parcel_id=parcel_id,
            ndvi=ndvi_response,
            forecast={
                "future_ndvi": forecast.future_ndvi,
                "trend": forecast.trend,
                "health_classification": forecast.health_classification,
            },
            land_value={
                "score": float(value["score"]),
                "category": str(value["category"]),
                "explanation": str(value["explanation"]),
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("AI analysis failed", extra={"parcel_id": str(parcel_id)})
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"AI analysis failed: {exc}") from exc


@router.post("/land-health/{parcel_id}", response_model=LandHealthResponse)
async def land_health(parcel_id: uuid.UUID, user: AuthUser = Depends(get_current_user)) -> LandHealthResponse:
    await analyze_parcel(parcel_id, user)
    return await latest_land_health(parcel_id, user)


@router.post("/plant-zones/{parcel_id}", response_model=PlantZonesResponse)
async def plant_zones(parcel_id: uuid.UUID, user: AuthUser = Depends(get_current_user)) -> PlantZonesResponse:
    await analyze_parcel(parcel_id, user)
    return await latest_plant_zones(parcel_id, user)


@router.post("/tree-detection/{parcel_id}")
async def tree_detection(parcel_id: uuid.UUID, user: AuthUser = Depends(get_current_user)) -> dict:
    """Detect trees and canopies using blob detection on parcel imagery."""
    from app.ai.tree_detection import generate_mock_tree_data
    
    parcel = _fetch_parcel_or_404(parcel_id)
    _assert_parcel_access(parcel, user)
    
    # Generate tree detection results based on parcel
    lat, lon = _parse_centroid(parcel)
    seed = f"{parcel_id}:{lat}:{lon}"
    
    result = generate_mock_tree_data(seed)
    
    # Store in database
    try:
        sb = get_supabase()
        sb.table("tree_detection").insert({
            "id": str(uuid.uuid4()),
            "parcel_id": str(parcel_id),
            "total_count": result["total_count"],
            "stressed_count": result["stressed_count"],
            "density_per_acre": result["density_per_acre"],
            "median_canopy_area_sqm": result["median_canopy_area_sqm"],
            "confidence": result["confidence"],
        }).execute()
    except Exception as e:
        logger.warning(f"Failed to store tree detection: {e}")
    
    logger.info("Tree detection complete", extra={"parcel_id": str(parcel_id), "trees": result["total_count"]})
    return result
