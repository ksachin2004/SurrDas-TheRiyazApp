#!/usr/bin/env python3
"""
Isolate the exact cause of the Pydantic recursion issue.
"""

import sys
sys.path.append('backend')

def test_basic_imports():
    """Test basic imports step by step."""
    try:
        print("1. Testing basic Pydantic import...")
        from pydantic import BaseModel
        print("✓ Basic Pydantic import successful")
        
        print("2. Testing simple schema creation...")
        class SimpleSchema(BaseModel):
            name: str
            value: int
        
        simple = SimpleSchema(name="test", value=42)
        print(f"✓ Simple schema works: {simple}")
        
        print("3. Testing config import...")
        from app.core.config import Settings
        print("✓ Config import successful")
        
        print("4. Testing config instantiation...")
        settings = Settings()
        print("✓ Config instantiation successful")
        
        print("5. Testing database models import...")
        from app.database.models import Base
        print("✓ Database models import successful")
        
        print("6. Testing schemas import...")
        from app.api.schemas import SessionCreate
        print("✓ Schemas import successful")
        
        print("7. Testing FastAPI app creation...")
        from fastapi import FastAPI
        app = FastAPI()
        print("✓ FastAPI app creation successful")
        
        print("8. Testing main app import...")
        from app.main import app
        print("✓ Main app import successful")
        
    except Exception as e:
        print(f"✗ Error at step: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_basic_imports()