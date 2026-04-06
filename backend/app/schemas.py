import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import LandHealthStatus, ParcelFileType, UserRole
from app.utils.geo import normalize_geojson_to_polygon


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    role: UserRole
    email: EmailStr
    created_at: Optional[datetime] = None


class ParcelCreate(BaseModel):
    landowner_id: uuid.UUID
    geojson: dict[str, Any]
    name: Optional[str] = None

    @field_validator("geojson")
    @classmethod
    def validate_polygon(cls, value: dict[str, Any]) -> dict[str, Any]:
        normalized = normalize_geojson_to_polygon(value)
        coordinates = normalized.get("coordinates")
        if not isinstance(coordinates, (list, tuple)) or not coordinates:
            raise ValueError("Polygon must include coordinates")
        ring = coordinates[0]
        if len(ring) < 4 or ring[0] != ring[-1]:
            raise ValueError("Polygon outer ring must be closed and contain at least 4 points")
        return normalized


class ParcelOut(BaseModel):
    id: uuid.UUID
    name: Optional[str] = None
    consultant_id: Optional[uuid.UUID] = None
    landowner_id: Optional[uuid.UUID] = None
    boundary_geojson: dict[str, Any] = Field(default_factory=dict)
    centroid_geojson: dict[str, Any] = Field(default_factory=dict)
    bbox_geojson: dict[str, Any] = Field(default_factory=dict)
    area_sq_meters: float = 0.0
    created_at: Optional[datetime] = None


class ParcelCreateResponse(BaseModel):
    parcel_id: uuid.UUID


class ParcelListItem(BaseModel):
    id: uuid.UUID
    consultant_id: Optional[uuid.UUID] = None
    landowner_id: Optional[uuid.UUID] = None
    area_sq_meters: float = 0.0
    created_at: Optional[datetime] = None


class ParcelListResponse(BaseModel):
    count: int
    items: list[ParcelListItem]


class ParcelFileCreate(BaseModel):
    type: ParcelFileType
    file_url: str


class ParcelAssignRequest(BaseModel):
    landowner_id: uuid.UUID


class ParcelFileOut(BaseModel):
    id: uuid.UUID
    parcel_id: uuid.UUID
    type: ParcelFileType
    file_url: str
    created_at: Optional[datetime] = None


class ParcelFilesResponse(BaseModel):
    count: int
    items: list[ParcelFileOut]


class ParcelAssignResponse(BaseModel):
    parcel_id: uuid.UUID
    landowner_id: uuid.UUID


class LayerToggle(BaseModel):
    key: str
    label: str
    enabled: bool
    layer_type: str
    source_url: Optional[str] = None


class ParcelMapLayersResponse(BaseModel):
    parcel_id: uuid.UUID
    boundary_geojson: dict[str, Any]
    layers: list[LayerToggle]


class TriggerApisResponse(BaseModel):
    parcel_id: uuid.UUID
    centroid: dict[str, float]
    signals: dict[str, Any]


class LandHealthBreakdown(BaseModel):
    ndvi: float
    rainfall: float
    soil: float
    temperature: float


class LandHealthResponse(BaseModel):
    score: float = Field(..., ge=0, le=100)
    status: str  # Changed from enum to str for flexibility
    breakdown: LandHealthBreakdown
    confidence: float = Field(..., ge=0, le=1)
    ndvi_trend: list[float]


class PlantZonesResponse(BaseModel):
    stressed: float
    sparse: float
    healthy: float
    dense: float


class TreeDetectionResponse(BaseModel):
    total_count: int
    stressed_count: int
    density_per_acre: float
    median_canopy_area_sqm: float
    confidence: float


class ValuationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    parcel_id: uuid.UUID
    estimated_value_usd: float
    confidence: float
    method: str
    created_at: datetime


class AuthUser(BaseModel):
    id: uuid.UUID
    role: UserRole
    email: EmailStr


class NdviPoint(BaseModel):
    date: str
    value: float


class NdviSeriesResponse(BaseModel):
    parcel_id: uuid.UUID
    ndvi_array: list[float]
    points: list[NdviPoint]
    trend: str
    variance: float


class LstmForecastResponse(BaseModel):
    future_ndvi: list[float]
    trend: str
    health_classification: str


class LandValueResponse(BaseModel):
    score: float
    category: str
    explanation: str


class AnalyzeResponse(BaseModel):
    parcel_id: uuid.UUID
    ndvi: NdviSeriesResponse
    forecast: LstmForecastResponse
    land_value: LandValueResponse


class RoleUpdateRequest(BaseModel):
    role: UserRole


