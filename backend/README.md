# Landroid Backend (FastAPI + Supabase/PostGIS)

Production-ready backend for geospatial parcels and AI-powered land intelligence.

## What is implemented

- Async FastAPI backend with modular routes and service layer.
- PostGIS schema for `users`, `parcels`, `parcel_files`, `land_health`, `plant_zones`, and `valuation`.
- Geo processing on parcel create: polygon validation, SRID 4326, centroid, bbox, and area.
- Auth dependency for Supabase JWT + role access control.
- AI modules:
  - M1 `POST /ai/land-health/{parcel_id}`
  - M2 `POST /ai/plant-zones/{parcel_id}`
- Consultant flow APIs:
  - `PATCH /parcels/{parcel_id}/assign`
  - `POST /parcels/{parcel_id}/files`
  - `POST /parcels/{parcel_id}/trigger-apis`
- GIS foundation API:
  - `GET /parcels/{parcel_id}/map-layers` for Boundary + Orthomosaic + NDVI + DEM toggles
- Real NDVI time-series via Planet Data API (PlanetScope imagery).
- Real weather time-series via Open-Meteo archive API.
- Real soil metrics via SoilGrids API.
- LSTM forecasting module for NDVI forward prediction and trend classification.
- Land value engine based on productivity, stability, trend, soil, and rainfall consistency.

## Project layout

```
backend/
  app/
      ndvi.py
    main.py
      users.py
    db.py
    models.py
    schemas.py
      planet_service.py
      ndvi_processing_service.py
    routes/
      parcels.py
      ai.py
    services/
      lstm_model.py
      land_value.py
      ndvi_service.py
      weather_service.py
      soil_service.py
    ai/
      land_health.py
      plant_zones.py
    utils/
      auth.py
      cache.py
      geo.py
      logging.py
  sql/schema.sql
  sample_data/
  tests/smoke_test.py
  requirements.txt
  .env.example
  run_local.py
```

## Local setup

1. Create database in Supabase or local PostgreSQL with PostGIS.
2. Run `sql/schema.sql`.
3. Configure environment variables, including Planet API key.
4. Install dependencies and run app.

```powershell
cd C:\Users\user\Desktop\agri\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python run_local.py
```

App URL: `http://localhost:8000`
OpenAPI docs: `http://localhost:8000/docs`

## Auth notes

- Provide a Bearer token in `Authorization` header.
- Claims expected: `sub` (UUID), `email`, and `role` (`admin`, `consultant`, or `landowner`).
- For local dev, set `DEV_BYPASS_AUTH=true` and use any structurally valid JWT.

## Role separation

- **Consultant** can create parcels, assign landowners, upload parcel files, and trigger AI runs.
- **Admin** can manage user roles and has full platform access.
- **Landowner** can only view assigned parcels, download parcel documents, and read latest AI insights.
- AI run endpoints are consultant-only:
  - `POST /ai/analyze/{parcel_id}`
  - `POST /ai/land-health/{parcel_id}` (compat endpoint)
  - `POST /ai/plant-zones/{parcel_id}` (compat endpoint)
- Landowner-safe read endpoints:
  - `GET /ai/land-health/{parcel_id}/latest`
  - `GET /ai/plant-zones/{parcel_id}/latest`
  - `GET /ai/results/{parcel_id}`

## NDVI time-series and LSTM endpoints

- `GET /ndvi/{parcel_id}`
  - Returns real Planet-based NDVI points, trend label, and variance.
- `POST /ai/analyze/{parcel_id}`
  - Runs full pipeline: NDVI history + weather/soil fetch + LSTM forecast + land value scoring.
- `GET /ai/results/{parcel_id}`
  - Returns persisted latest analysis outputs.

## Admin role endpoint

- `PATCH /users/{id}/role`
  - Body: `{ "role": "consultant" }` (or `admin`, `landowner`)

## Boundary input formats

`POST /parcels` accepts and normalizes these to Polygon automatically:

- `Polygon` geometry
- `Feature` containing `Polygon`
- `FeatureCollection` (first feature used)
- closed `LineString` (converted to Polygon)

## API examples

### 1) Create parcel

`POST /parcels`

```json
{
  "landowner_id": "5a84f2d0-9f1e-4da4-a782-a00393af16b4",
  "geojson": {
    "type": "Polygon",
    "coordinates": [
      [
        [36.8219, -1.2921],
        [36.8280, -1.2921],
        [36.8280, -1.2980],
        [36.8219, -1.2980],
        [36.8219, -1.2921]
      ]
    ]
  }
}
```

### 2) List parcels

- Consultant: receives all parcels.
- Landowner: receives only assigned parcels.

`GET /parcels`

Example response:

```json
{
  "count": 1,
  "items": [
    {
      "id": "34cf2e2b-d5b5-4129-8d0e-f7a73b821916",
      "consultant_id": "72d0b96d-bf94-4b77-aa0d-6c3fa3302fdb",
      "landowner_id": "5a84f2d0-9f1e-4da4-a782-a00393af16b4",
      "area_sq_meters": 346510.75,
      "created_at": "2026-04-06T09:31:27.320Z"
    }
  ]
}
```

### 3) Get parcel by id

`GET /parcels/{id}`

### 3.1) Assign parcel to landowner (consultant only)

`PATCH /parcels/{id}/assign`

```json
{
  "landowner_id": "5a84f2d0-9f1e-4da4-a782-a00393af16b4"
}
```

### 3.2) Upload parcel layer/document metadata (consultant only)

`POST /parcels/{id}/files`

```json
{
  "type": "orthomosaic",
  "file_url": "https://your-storage/path/orthomosaic.tif"
}
```

### 3.3) Get map layers for GIS viewer

`GET /parcels/{id}/map-layers`

Returns boundary GeoJSON and toggle-ready layer metadata for `boundary`, `orthomosaic`, `ndvi`, and `dem`.

### 3.4) Trigger open-signal fetch simulation (consultant only)

`POST /parcels/{id}/trigger-apis`

Returns centroid and simulated NDVI/rainfall/temperature/soil payload for dashboard use.

### 4) Get NDVI history (real Planet imagery)

`GET /ndvi/{parcel_id}`

### 5) Run full AI analysis (LSTM + value)

`POST /ai/analyze/{parcel_id}`

### 6) Fetch latest AI results

`GET /ai/results/{parcel_id}`

### 7) M1 Land health (compat)

`POST /ai/land-health/{parcel_id}`

Example response:

```json
{
  "score": 58.2,
  "status": "Moderate",
  "breakdown": {
    "ndvi": 65.0,
    "rainfall": 50.0,
    "soil": 55.0,
    "temperature": 60.0
  },
  "confidence": 0.82,
  "ndvi_trend": [0.49, 0.52, 0.56, 0.59, 0.6, 0.58, 0.55, 0.53]
}
```

### 8) M2 Plant zones (compat)

`POST /ai/plant-zones/{parcel_id}`

- Optional multipart file field: `ndvi_raster` (GeoTIFF).
- If omitted, endpoint uses mock NDVI raster.

Example response:

```json
{
  "stressed": 12.5,
  "sparse": 20.3,
  "healthy": 45.2,
  "dense": 22.0
}
```

## Running tests

```powershell
cd C:\Users\user\Desktop\agri\backend
pytest -q
```

## Planet setup

1. Generate a Planet API key from your Planet account.
2. Set in `.env`:
   - `PLANET_API_KEY`
   - `PLANET_ITEM_TYPE` (default `PSScene`)
   - `PLANET_ASSET_TYPE` (default `ortho_analytic_4b_sr`)
3. Restart backend.

## Sample data

- `sample_data/users_seed.json`
- `sample_data/parcel_example.geojson`

