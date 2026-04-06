import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.db import get_supabase
from app.models import UserRole
from app.schemas import AuthUser, RoleUpdateRequest
from app.utils.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
async def list_users():
    """List all users."""
    try:
        sb = get_supabase()
        response = sb.table("users").select("*").order("created_at", desc=True).execute()
        users = []
        for row in response.data:
            users.append({
                "id": row.get("id"),
                "name": row.get("name") or row.get("email", "Unknown"),
                "role": row.get("role", "landowner"),
                "email": row.get("email"),
                "created_at": row.get("created_at"),
            })
        return users
    except Exception as exc:
        logger.exception("User listing failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.get("/me")
async def get_current_user_info(user: AuthUser = Depends(get_current_user)):
    """Get current authenticated user profile."""
    try:
        sb = get_supabase()
        response = sb.table("users").select("*").eq("id", str(user.id)).limit(1).execute()
        if not response.data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        row = response.data[0]
        return {
            "id": row.get("id"),
            "name": row.get("name") or row.get("email", "Unknown"),
            "role": row.get("role", "landowner"),
            "email": row.get("email"),
            "created_at": row.get("created_at"),
        }
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("User fetch failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.post("/ensure")
async def ensure_user(email: str, name: str, role: str):
    """Get or create a user by email."""
    try:
        sb = get_supabase()
        normalized_role = role if role in {r.value for r in UserRole} else UserRole.landowner.value
        
        # Check if user exists
        response = sb.table("users").select("*").eq("email", email).execute()
        if response.data:
            row = response.data[0]
            return {
                "id": row.get("id"),
                "name": row.get("name") or name,
                "role": row.get("role") or normalized_role,
                "email": row.get("email"),
                "created_at": row.get("created_at"),
            }
        
        # Create new user
        new_user = {
            "id": str(uuid.uuid4()),
            "name": name,
            "role": normalized_role,
            "email": email
        }
        response = sb.table("users").insert(new_user).execute()
        row = response.data[0]
        return {
            "id": row.get("id"),
            "name": row.get("name") or name,
            "role": row.get("role") or normalized_role,
            "email": row.get("email"),
            "created_at": row.get("created_at"),
        }
    except Exception as exc:
        logger.exception("User ensure failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc


@router.patch("/{user_id}/role")
async def update_user_role(
    user_id: uuid.UUID,
    payload: RoleUpdateRequest,
    current_user: AuthUser = Depends(get_current_user),
):
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admin can update roles")

    try:
        sb = get_supabase()
        response = sb.table("users").update({"role": payload.role.value}).eq("id", str(user_id)).execute()
        if not response.data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return response.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Role update failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc

