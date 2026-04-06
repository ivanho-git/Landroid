import os
import uuid
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, Header, HTTPException, status
from jose import JWTError, jwt

from app.models import UserRole
from app.schemas import AuthUser

# Load .env from backend directory
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

JWT_ALGORITHMS = ["HS256", "RS256"]


def _decode_token(token: str) -> dict[str, Any]:
    # Check DEV_BYPASS_AUTH first - if enabled, skip signature verification
    if os.getenv("DEV_BYPASS_AUTH", "false").lower() == "true":
        try:
            return jwt.get_unverified_claims(token)
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token format")

    # Production mode - verify signature
    secret = os.getenv("SUPABASE_JWT_SECRET")
    if secret:
        return jwt.decode(token, secret, algorithms=JWT_ALGORITHMS, options={"verify_aud": False})

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="SUPABASE_JWT_SECRET is not configured",
    )


def get_current_user(authorization: str = Header(...)) -> AuthUser:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authorization header")

    token = authorization.split(" ", 1)[1]
    try:
        claims = _decode_token(token)
        role = claims.get("role") or claims.get("app_metadata", {}).get("role")
        sub = claims.get("sub")
        email = claims.get("email", "unknown@example.com")
        if not sub or role not in {UserRole.admin.value, UserRole.consultant.value, UserRole.landowner.value}:
            raise ValueError("Missing required JWT claims")
        return AuthUser(id=uuid.UUID(sub), role=role, email=email)
    except (JWTError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc


def require_roles(*roles: UserRole):
    allowed = {role.value for role in roles}

    def role_dependency(user: AuthUser = Depends(get_current_user)) -> AuthUser:
        if user.role.value not in allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user

    return role_dependency

