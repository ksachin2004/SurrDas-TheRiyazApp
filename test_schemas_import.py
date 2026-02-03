#!/usr/bin/env python3
"""
Test if schemas can be imported without recursion error.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    print("Testing schema imports...")
    from backend.app.api.schemas import SessionCreate, SessionResponse
    print("Schema imports successful!")
    
    # Test creating a simple schema instance
    from datetime import date, datetime
    
    session_data = {
        "date": date.today(),
        "start_time": datetime.now(),
        "duration_minutes": 45,
        "raga": "Yaman",
        "practice_type": "akar",
        "self_assessed_quality": 4,
        "fatigue_level": 2
    }
    
    session_create = SessionCreate(**session_data)
    print(f"Schema creation successful: {session_create.raga}")
    
except Exception as e:
    print(f"Schema import/creation failed: {e}")
    import traceback
    traceback.print_exc()