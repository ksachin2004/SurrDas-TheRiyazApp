#!/usr/bin/env python3
"""
Test script to isolate the Pydantic recursion issue.
"""

def test_models_only():
    """Test importing models only."""
    try:
        from backend.app.database.models import RiyazSession
        print("✓ Models import successfully")
        return True
    except Exception as e:
        print(f"✗ Models import failed: {e}")
        return False

def test_schemas_only():
    """Test importing schemas only."""
    try:
        from backend.app.api.schemas import SessionCreate
        print("✓ Schemas import successfully")
        return True
    except Exception as e:
        print(f"✗ Schemas import failed: {e}")
        return False

def test_enums_only():
    """Test importing enums only."""
    try:
        from backend.app.core.enums import PracticeType, Mood
        print("✓ Enums import successfully")
        return True
    except Exception as e:
        print(f"✗ Enums import failed: {e}")
        return False

def test_analytics_service():
    """Test importing analytics service."""
    try:
        from backend.app.services.analytics_service import AnalyticsService
        print("✓ Analytics service imports successfully")
        return True
    except Exception as e:
        print(f"✗ Analytics service import failed: {e}")
        return False

def test_analytics_api():
    """Test importing analytics API."""
    try:
        from backend.app.api.analytics import router
        print("✓ Analytics API imports successfully")
        return True
    except Exception as e:
        print(f"✗ Analytics API import failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing Pydantic recursion issue...")
    
    # Test each component individually
    test_enums_only()
    test_models_only()
    test_schemas_only()
    test_analytics_service()
    test_analytics_api()
    
    print("\nTesting complete!")