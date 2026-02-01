"""
Simple API test script to verify the Riyaz Tracker backend is working.

Tests the health check and session creation endpoints.
"""

import json
import sys
from datetime import datetime

import requests


def test_health_endpoint():
    """Test the health check endpoint."""
    try:
        response = requests.get("http://127.0.0.1:8000/health/")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Health check passed: {data['status']}")
            print(f"  Database connected: {data['database_connected']}")
            print(f"  Data directories exist: {data['data_directories_exist']}")
            return True
        else:
            print(f"✗ Health check failed: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to server. Is it running on http://127.0.0.1:8000?")
        return False
    except Exception as e:
        print(f"✗ Health check error: {e}")
        return False


def test_session_creation():
    """Test creating a new riyaz session."""
    try:
        session_data = {
            "date": datetime.now().isoformat(),
            "start_time": datetime.now().isoformat(),
            "duration_minutes": 30,
            "raga": "Yaman",
            "practice_type": "akar",
            "self_assessed_quality": 4,
            "fatigue_level": 2,
            "notes": "API test session"
        }
        
        response = requests.post(
            "http://127.0.0.1:8000/sessions/",
            json=session_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 201:
            data = response.json()
            print(f"✓ Session created successfully: {data['session_id']}")
            print(f"  Raga: {data['raga']}")
            print(f"  Duration: {data['duration_minutes']} minutes")
            return True
        else:
            print(f"✗ Session creation failed: {response.status_code}")
            print(f"  Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"✗ Session creation error: {e}")
        return False


def test_session_listing():
    """Test listing riyaz sessions."""
    try:
        response = requests.get("http://127.0.0.1:8000/sessions/")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Session listing successful: {data['total_count']} sessions found")
            if data['sessions']:
                latest = data['sessions'][0]
                print(f"  Latest session: {latest['raga']} ({latest['duration_minutes']}min)")
            return True
        else:
            print(f"✗ Session listing failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Session listing error: {e}")
        return False


def main():
    """Run all API tests."""
    print("Testing Riyaz Tracker API...")
    print("=" * 40)
    
    tests = [
        ("Health Check", test_health_endpoint),
        ("Session Creation", test_session_creation),
        ("Session Listing", test_session_listing),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        result = test_func()
        results.append((test_name, result))
    
    # Summary
    print("\n" + "=" * 40)
    print("API Test Results:")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "PASSED" if result else "FAILED"
        print(f"  {test_name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All API tests passed! The backend is working correctly.")
        sys.exit(0)
    else:
        print("❌ Some API tests failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()