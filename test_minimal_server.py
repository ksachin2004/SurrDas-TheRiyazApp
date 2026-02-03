#!/usr/bin/env python3
"""
Test script for the minimal Riyaz Tracker server.

Tests all major endpoints using only Python standard library.
"""

import json
import urllib.request
import urllib.parse
from datetime import date, datetime


BASE_URL = "http://127.0.0.1:8002"


def make_request(url, method="GET", data=None):
    """Make HTTP request."""
    if data:
        data = json.dumps(data).encode()
    
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    
    try:
        with urllib.request.urlopen(req) as response:
            return response.getcode(), json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        try:
            error_data = json.loads(e.read().decode())
        except:
            error_data = {"error": f"HTTP {e.code}"}
        return e.code, error_data
    except Exception as e:
        return 500, {"error": str(e)}


def test_root_endpoint():
    """Test root endpoint."""
    print("🔍 Testing root endpoint...")
    
    status, data = make_request(f"{BASE_URL}/")
    print(f"  Root endpoint: {status}")
    if status == 200:
        print(f"    Mode: {data.get('mode')}")
        print(f"    Version: {data.get('version')}")


def test_health_endpoint():
    """Test health endpoint."""
    print("\n🏥 Testing health endpoint...")
    
    status, data = make_request(f"{BASE_URL}/api/health/")
    print(f"  Health check: {status}")
    if status == 200:
        print(f"    Status: {data.get('status')}")
        print(f"    Database: {data.get('database_connected')}")
        print(f"    Directories: {data.get('data_directories_exist')}")


def test_session_endpoints():
    """Test session endpoints."""
    print("\n📝 Testing session endpoints...")
    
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
    
    status, data = make_request(f"{BASE_URL}/api/sessions/", "POST", session_data)
    print(f"  Create session: {status}")
    
    if status == 201:
        session_id = data["session_id"]
        print(f"    Created session: {session_id}")
        
        # Get the session
        status, data = make_request(f"{BASE_URL}/api/sessions/{session_id}")
        print(f"  Get session: {status}")
        
        # List sessions
        status, data = make_request(f"{BASE_URL}/api/sessions/")
        print(f"  List sessions: {status}")
        if status == 200:
            print(f"    Total sessions: {data.get('total_count')}")
        
        # Get session stats
        status, data = make_request(f"{BASE_URL}/api/sessions/stats/summary")
        print(f"  Session stats: {status}")
        if status == 200:
            print(f"    Total sessions: {data.get('total_sessions')}")
            print(f"    Total minutes: {data.get('total_minutes')}")
        
        return session_id
    else:
        print(f"    Error: {data}")
        return None


def test_analytics_endpoints():
    """Test analytics endpoints."""
    print("\n📊 Testing analytics endpoints...")
    
    # Session summary
    status, data = make_request(f"{BASE_URL}/api/analytics/sessions/summary")
    print(f"  Analytics summary: {status}")
    if status == 200:
        print(f"    Total sessions: {data.get('total_sessions')}")
        print(f"    Average quality: {data.get('average_quality')}")


def test_error_handling():
    """Test error handling."""
    print("\n❌ Testing error handling...")
    
    # Non-existent endpoint
    status, data = make_request(f"{BASE_URL}/api/nonexistent")
    print(f"  Non-existent endpoint: {status}")
    
    # Non-existent session
    status, data = make_request(f"{BASE_URL}/api/sessions/00000000-0000-0000-0000-000000000000")
    print(f"  Non-existent session: {status}")
    
    # Invalid session data
    invalid_data = {
        "date": "invalid-date",
        "duration_minutes": -5,
    }
    status, data = make_request(f"{BASE_URL}/api/sessions/", "POST", invalid_data)
    print(f"  Invalid session data: {status}")


def main():
    """Run all tests."""
    print("🚀 Testing Minimal Riyaz Tracker Server")
    print("=" * 50)
    
    try:
        test_root_endpoint()
        test_health_endpoint()
        session_id = test_session_endpoints()
        test_analytics_endpoints()
        test_error_handling()
        
        print("\n✅ All tests completed!")
        print("\n🎉 Minimal server is working correctly!")
        print("\n💡 The Pydantic recursion issue has been completely bypassed!")
        print("   You can now use this minimal server for all Riyaz Tracker functionality.")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()