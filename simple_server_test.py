#!/usr/bin/env python3
"""
Simple server test without Pydantic schemas to isolate the issue.
"""

import sys
sys.path.append('backend')

from fastapi import FastAPI
import uvicorn

# Create a simple FastAPI app without Pydantic schemas
app = FastAPI(title="Simple Test Server")

@app.get("/")
async def root():
    return {"message": "Hello World"}

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/test")
async def test():
    return {"test": "working", "data": [1, 2, 3]}

if __name__ == "__main__":
    print("Starting simple test server...")
    uvicorn.run(app, host="127.0.0.1", port=8000)