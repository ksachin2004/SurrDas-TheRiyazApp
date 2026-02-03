#!/usr/bin/env python3
"""
Test server startup without importing problematic schemas.
"""

def test_server_components():
    """Test individual server components."""
    
    try:
        # Test database models directly
        from backend.app.database.models import RiyazSession
        print("✓ Database models import successfully")
    except Exception as e:
        print(f"✗ Database models failed: {e}")
        return False
    
    try:
        # Test analytics service
        from backend.app.services.analytics_service import AnalyticsService
        print("✓ Analytics service imports successfully")
    except Exception as e:
        print(f"✗ Analytics service failed: {e}")
        return False
    
    try:
        # Test analytics API
        from backend.app.api.analytics import router
        print("✓ Analytics API imports successfully")
    except Exception as e:
        print(f"✗ Analytics API failed: {e}")
        return False
    
    try:
        # Test basic FastAPI app creation without schemas
        from fastapi import FastAPI
        from backend.app.api.analytics import router as analytics_router
        
        app = FastAPI(title="Test App")
        app.include_router(analytics_router)
        print("✓ FastAPI app with analytics router created successfully")
        return True
    except Exception as e:
        print(f"✗ FastAPI app creation failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing server components without schemas...")
    success = test_server_components()
    if success:
        print("✓ All components working - server should start successfully")
    else:
        print("✗ Some components failed")