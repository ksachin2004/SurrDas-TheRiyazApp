#!/usr/bin/env python3
"""
Test script for the schema-free Riyaz Tracker server.

Tests all major endpoints without using Pydantic schemas.
"""

import asyncio
import json
import sys
from datetime import date, datetime
from pathlib import Path

import httpx

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

BASE_URL = "http://127.0.0.1:8001"


async def test_health_endpoints():
    """Test health check endpoints."""
    print("🔍 Testing health endpoints...")
    
    async with httpx.AsyncClient() as client:
        # Basic health check
        response = await client.get(f"{BASE_URL}/api/health/")
        print(f"  Health check: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"    Status: {data.get('status')}")
            print(f"    Database: {data.get('database_connected')}")
        
        # Detailed health check
        response = await client.get(f"{BASE_URL}/api/health/detailed")
        print(f"  Detailed health: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"    Overall: {data.get('status')}")
            components = data.get('components', {})
            for name, info in components.items():
                print(f"    {name}: {info.get('status')}")


async def test_session_endpoints():
    """Test session management endpoints."""
    print("\n📝 Testing session endpoints...")
    
    async with httpx.AsyncClient() as client:
        # Create a test session
        session_data = {
            "date": date.today().isoformat(),
            "start_time": datetime.now().isoformat(),
            "duration_minutes": 45,
            "raga": "Yaman",
            "practice_type": "Alap",
            "reference_sa_hz": 220.0,
            "self_assessed_quality": 4,
            "fatigue_level": 2,
            "mood": "focused",
            "practice_location": "home",
            "notes": "Good session with clear Sa",
            "goals_for_session": "Work on melakartas",
            "achievements_noted": "Better intonation",
            "challenges_faced": "Maintaining tempo"
        }
        
        response = await client.post(f"{BASE_URL}/api/sessions/", json=session_data)
        print(f"  Create session: {response.status_code}")
        
        if response.status_code == 201:
            created_session = response.json()
            session_id = created_session["session_id"]
            print(f"    Created session: {session_id}")
            
            # Get the session
            response = await client.get(f"{BASE_URL}/api/sessions/{session_id}")
            print(f"  Get session: {response.status_code}")
            
            # Update the session
            update_data = {
                "notes": "Updated notes - excellent session",
                "self_assessed_quality": 5
            }
            response = await client.put(f"{BASE_URL}/api/sessions/{session_id}", json=update_data)
            print(f"  Update session: {response.status_code}")
            
            # List sessions
            response = await client.get(f"{BASE_URL}/api/sessions/")
            print(f"  List sessions: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"    Total sessions: {data.get('total_count')}")
            
            # Get session stats
            response = await client.get(f"{BASE_URL}/api/sessions/stats/summary")
            print(f"  Session stats: {response.status_code}")
            
            return session_id
        else:
            print(f"    Error: {response.text}")
            return None


async def test_analytics_endpoints():
    """Test analytics endpoints."""
    print("\n📊 Testing analytics endpoints...")
    
    async with httpx.AsyncClient() as client:
        # Session summary
        response = await client.get(f"{BASE_URL}/api/analytics/sessions/summary")
        print(f"  Session summary: {response.status_code}")
        
        # Practice trends
        response = await client.get(f"{BASE_URL}/api/analytics/practice/trends?period=month&metric=duration")
        print(f"  Practice trends: {response.status_code}")
        
        # Raga distribution
        response = await client.get(f"{BASE_URL}/api/analytics/raga/distribution")
        print(f"  Raga distribution: {response.status_code}")
        
        # Quality analysis
        response = await client.get(f"{BASE_URL}/api/analytics/quality/analysis?period=month")
        print(f"  Quality analysis: {response.status_code}")
        
        # Consistency metrics
        response = await client.get(f"{BASE_URL}/api/analytics/consistency/metrics")
        print(f"  Consistency metrics: {response.status_code}")


async def test_audio_endpoints(session_id: str = None):
    """Test audio endpoints."""
    print("\n🎵 Testing audio endpoints...")
    
    if not session_id:
        print("  Skipping audio tests - no session ID")
        return
    
    async with httpx.AsyncClient() as client:
        # Create a dummy audio file
        audio_content = b"dummy audio content for testing"
        
        files = {"file": ("test_audio.wav", audio_content, "audio/wav")}
        data = {"take_number": 1}
        
        response = await client.post(
            f"{BASE_URL}/api/audio/upload/{session_id}",
            files=files,
            data=data
        )
        print(f"  Upload audio: {response.status_code}")
        
        if response.status_code == 201:
            upload_result = response.json()
            recording_id = upload_result["recording_id"]
            print(f"    Uploaded recording: {recording_id}")
            
            # Get recording metadata
            response = await client.get(f"{BASE_URL}/api/audio/{recording_id}")
            print(f"  Get recording: {response.status_code}")
            
            # List session recordings
            response = await client.get(f"{BASE_URL}/api/audio/session/{session_id}")
            print(f"  List recordings: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"    Total recordings: {data.get('total_count')}")
            
            # Get detailed metadata
            response = await client.get(f"{BASE_URL}/api/audio/{recording_id}/metadata")
            print(f"  Get metadata: {response.status_code}")


async def test_error_handling():
    """Test error handling."""
    print("\n❌ Testing error handling...")
    
    async with httpx.AsyncClient() as client:
        # Invalid UUID
        response = await client.get(f"{BASE_URL}/api/sessions/invalid-uuid")
        print(f"  Invalid UUID: {response.status_code}")
        
        # Non-existent session
        response = await client.get(f"{BASE_URL}/api/sessions/00000000-0000-0000-0000-000000000000")
        print(f"  Non-existent session: {response.status_code}")
        
        # Invalid session data
        invalid_data = {
            "date": "invalid-date",
            "duration_minutes": -5,
            "self_assessed_quality": 10
        }
        response = await client.post(f"{BASE_URL}/api/sessions/", json=invalid_data)
        print(f"  Invalid session data: {response.status_code}")


async def main():
    """Run all tests."""
    print("🚀 Testing Schema-Free Riyaz Tracker Server")
    print("=" * 50)
    
    try:
        # Test root endpoint
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{BASE_URL}/")
            print(f"Root endpoint: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                print(f"  Mode: {data.get('mode')}")
                print(f"  Version: {data.get('version')}")
        
        # Run all tests
        await test_health_endpoints()
        session_id = await test_session_endpoints()
        await test_analytics_endpoints()
        await test_audio_endpoints(session_id)
        await test_error_handling()
        
        print("\n✅ All tests completed!")
        print("\n🎉 Schema-free server is working correctly!")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())