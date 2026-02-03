#!/usr/bin/env python3
"""
Run the schema-free Riyaz Tracker server.

This script starts the FastAPI server without Pydantic schemas
to avoid the deep recursion issues on Windows systems.
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

if __name__ == "__main__":
    import uvicorn
    
    print("🚀 Starting Schema-Free Riyaz Tracker Server")
    print("=" * 50)
    print("Mode: Schema-Free (Manual Validation)")
    print("URL: http://127.0.0.1:8001")
    print("Docs: http://127.0.0.1:8001/docs")
    print("=" * 50)
    
    uvicorn.run(
        "backend.app.main_free:app",
        host="127.0.0.1",
        port=8001,
        reload=True,
        log_level="info",
    )