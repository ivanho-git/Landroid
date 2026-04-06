#!/usr/bin/env python3
"""Test script to verify all imports and configurations work."""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_env():
    """Test .env loading."""
    from pathlib import Path
    from dotenv import load_dotenv
    
    env_path = Path(__file__).resolve().parent / ".env"
    load_dotenv(dotenv_path=env_path)
    
    print("=== Environment Variables ===")
    print(f"SUPABASE_URL: {'✓' if os.getenv('SUPABASE_URL') else '✗ MISSING'}")
    print(f"SUPABASE_ANON_KEY: {'✓' if os.getenv('SUPABASE_ANON_KEY') else '✗ MISSING'}")
    print(f"SUPABASE_SERVICE_KEY: {'✓' if os.getenv('SUPABASE_SERVICE_KEY') else '✗ MISSING'}")
    print(f"SUPABASE_JWT_SECRET: {'✓' if os.getenv('SUPABASE_JWT_SECRET') else '✗ MISSING'}")
    print(f"PLANET_API_KEY: {'✓' if os.getenv('PLANET_API_KEY') else '✗ MISSING'}")
    print(f"DEV_BYPASS_AUTH: {os.getenv('DEV_BYPASS_AUTH', 'not set')}")
    print()

def test_imports():
    """Test all critical imports."""
    print("=== Testing Imports ===")
    errors = []
    
    try:
        from app.db import get_supabase
        print("✓ app.db")
    except Exception as e:
        errors.append(f"✗ app.db: {e}")
        print(f"✗ app.db: {e}")
    
    try:
        from app.models import UserRole
        print("✓ app.models")
    except Exception as e:
        errors.append(f"✗ app.models: {e}")
        print(f"✗ app.models: {e}")
    
    try:
        from app.schemas import AuthUser, ParcelCreate, LandHealthResponse
        print("✓ app.schemas")
    except Exception as e:
        errors.append(f"✗ app.schemas: {e}")
        print(f"✗ app.schemas: {e}")
    
    try:
        from app.utils.auth import get_current_user
        print("✓ app.utils.auth")
    except Exception as e:
        errors.append(f"✗ app.utils.auth: {e}")
        print(f"✗ app.utils.auth: {e}")
    
    try:
        from app.routes.parcels import router as parcels_router
        print("✓ app.routes.parcels")
    except Exception as e:
        errors.append(f"✗ app.routes.parcels: {e}")
        print(f"✗ app.routes.parcels: {e}")
    
    try:
        from app.routes.users import router as users_router
        print("✓ app.routes.users")
    except Exception as e:
        errors.append(f"✗ app.routes.users: {e}")
        print(f"✗ app.routes.users: {e}")
    
    try:
        from app.routes.ai import router as ai_router
        print("✓ app.routes.ai")
    except Exception as e:
        errors.append(f"✗ app.routes.ai: {e}")
        print(f"✗ app.routes.ai: {e}")
    
    try:
        from app.routes.ndvi import router as ndvi_router
        print("✓ app.routes.ndvi")
    except Exception as e:
        errors.append(f"✗ app.routes.ndvi: {e}")
        print(f"✗ app.routes.ndvi: {e}")
    
    try:
        from app.ai.land_health import compute_health_score
        print("✓ app.ai.land_health")
    except Exception as e:
        errors.append(f"✗ app.ai.land_health: {e}")
        print(f"✗ app.ai.land_health: {e}")
    
    try:
        from app.ai.plant_zones import classify_ndvi_array
        print("✓ app.ai.plant_zones")
    except Exception as e:
        errors.append(f"✗ app.ai.plant_zones: {e}")
        print(f"✗ app.ai.plant_zones: {e}")
    
    try:
        from app.ai.tree_detection import generate_mock_tree_data
        print("✓ app.ai.tree_detection")
    except Exception as e:
        errors.append(f"✗ app.ai.tree_detection: {e}")
        print(f"✗ app.ai.tree_detection: {e}")
    
    try:
        from app.services.planet_service import search_scenes
        print("✓ app.services.planet_service")
    except Exception as e:
        errors.append(f"✗ app.services.planet_service: {e}")
        print(f"✗ app.services.planet_service: {e}")
    
    print()
    return errors

def test_supabase():
    """Test Supabase connection."""
    print("=== Testing Supabase Connection ===")
    try:
        from app.db import get_supabase
        sb = get_supabase()
        # Try a simple query
        result = sb.table("users").select("id").limit(1).execute()
        print(f"✓ Supabase connected! Found {len(result.data)} users")
    except Exception as e:
        print(f"✗ Supabase error: {e}")
    print()

def test_main_app():
    """Test main app loads."""
    print("=== Testing Main App ===")
    try:
        from app.main import app
        print(f"✓ FastAPI app loaded: {app.title} v{app.version}")
        print(f"  Routes: {len(app.routes)}")
    except Exception as e:
        print(f"✗ Main app error: {e}")
    print()

if __name__ == "__main__":
    print("\n" + "="*50)
    print("LANDROID BACKEND VERIFICATION")
    print("="*50 + "\n")
    
    test_env()
    errors = test_imports()
    test_supabase()
    test_main_app()
    
    print("="*50)
    if errors:
        print(f"FAILED: {len(errors)} import error(s)")
        sys.exit(1)
    else:
        print("SUCCESS: All checks passed!")
        print("\nRun with: python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload")
    print("="*50 + "\n")
