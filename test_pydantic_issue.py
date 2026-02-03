#!/usr/bin/env python3
"""
Minimal test to isolate the Pydantic recursion issue.
"""

import sys
import os

# Add the backend directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_enum_import():
    """Test importing enums directly."""
    try:
        from app.core.enums import PracticeType, Mood
        print("✓ Enums imported successfully")
        print(f"PracticeType values: {list(PracticeType)}")
        print(f"Mood values: {list(Mood)}")
        return True
    except Exception as e:
        print(f"✗ Failed to import enums: {e}")
        return False

def test_schema_import():
    """Test importing schemas directly."""
    try:
        from app.api.schemas import SessionCreate
        print("✓ Schemas imported successfully")
        return True
    except Exception as e:
        print(f"✗ Failed to import schemas: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_minimal_schema():
    """Test creating a minimal schema with enums."""
    try:
        from pydantic import BaseModel
        from app.core.enums import PracticeType, Mood
        
        class TestSchema(BaseModel):
            practice_type: PracticeType
            mood: Mood
        
        # Try to create an instance
        test_instance = TestSchema(
            practice_type=PracticeType.AKAR,
            mood=Mood.FOCUSED
        )
        print("✓ Minimal schema with enums works")
        print(f"Test instance: {test_instance}")
        return True
    except Exception as e:
        print(f"✗ Failed to create minimal schema: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Testing Pydantic recursion issue...")
    print("=" * 50)
    
    # Test 1: Import enums
    print("\n1. Testing enum import:")
    enum_ok = test_enum_import()
    
    # Test 2: Import minimal schema
    print("\n2. Testing minimal schema:")
    if enum_ok:
        minimal_ok = test_minimal_schema()
    else:
        minimal_ok = False
    
    # Test 3: Import full schemas
    print("\n3. Testing full schema import:")
    if minimal_ok:
        schema_ok = test_schema_import()
    else:
        schema_ok = False
    
    print("\n" + "=" * 50)
    if schema_ok:
        print("✓ All tests passed - no Pydantic recursion issue")
    else:
        print("✗ Pydantic recursion issue detected")