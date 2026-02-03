#!/usr/bin/env python3
"""
Test minimal schemas to isolate recursion issue.
"""

import sys
sys.path.append('backend')

def test_minimal_schemas():
    """Test minimal schemas."""
    try:
        print("Testing minimal schemas...")
        
        from app.api.schemas_minimal import SessionCreateMinimal, SessionResponseMinimal
        from datetime import date, datetime
        
        # Test creation
        session_data = {
            "date": date.today(),
            "start_time": datetime.now(),
            "duration_minutes": 30,
            "raga": "Yaman",
            "practice_type": "akar",
            "self_assessed_quality": 4,
            "fatigue_level": 2,
            "mood": "focused",
            "notes": "Test session"
        }
        
        session = SessionCreateMinimal(**session_data)
        print(f"✓ Minimal schema creation works: {session.raga}")
        
        # Test response schema
        response_data = {
            "session_id": "test-123",
            **session_data
        }
        
        response = SessionResponseMinimal(**response_data)
        print(f"✓ Minimal response schema works: {response.session_id}")
        
        print("✓ Minimal schemas work fine!")
        
    except Exception as e:
        print(f"✗ Error with minimal schemas: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_minimal_schemas()