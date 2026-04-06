"""Models - simplified enums only (no SQLAlchemy ORM, using Supabase client)"""
import enum


class UserRole(str, enum.Enum):
    admin = "admin"
    consultant = "consultant"
    landowner = "landowner"


class ParcelFileType(str, enum.Enum):
    orthomosaic = "orthomosaic"
    ndvi = "ndvi"
    dem = "dem"


class LandHealthStatus(str, enum.Enum):
    healthy = "Healthy"
    moderate = "Moderate"
    at_risk = "At Risk"

