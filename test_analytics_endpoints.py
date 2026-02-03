#!/usr/bin/env python3
"""
Test script for analytics endpoints to verify the data model implementation.
"""

import asyncio
import httpx
import json
from datetime import datetime, date
import uuid

BASE_URL = "http://localhost:8000"

async def test_analytics_endpoints():
    """Test the analytics endpoints."""
    
    async with httpx.AsyncClient() as client:
        print("Testing Analytics Endpoints...")
        
        # Test health check first
        try:
            response = await client.get(f"{BASE_URL}/health")
            print(f"Health check: {response.status_code}")
            if response.status_code == 200:
                print(f"Health response: {response.json()}")
            else:
                print(f"Health check failed: {response.text}")
                return
        except Exception as e:
            print(f"Failed to connect to server: {e}")
            return
        
        # Test analytics insights endpoint
        try:
            response = await client.get(f"{BASE_URL}/analytics/insights")
            print(f"Analytics insights: {response.status_code}")
            if response.status_code == 200:
                insights = response.json()
                print(f"Insights response: {json.dumps(insights, indent=2)}")
            else:
                print(f"Analytics insights failed: {response.text}")
        except Exception as e:
            print(f"Analytics insights error: {e}")
        
        # Test session metrics endpoint
        try:
            # Create a test session first
            session_data = {
                "date": date.today().isoformat(),
                "start_time": datetime.now().isoformat(),
                "duration_minutes": 30,
                "raga": "Yaman",
                "practice_type": "akar",
                "self_assessed_quality": 4,
                "fatigue_level": 2,
                "mood": "focused"
            }
            
            session_response = await client.post(f"{BASE_URL}/sessions", json=session_data)
            print(f"Create session: {session_response.status_code}")
            
            if session_response.status_code == 201:
                session = session_response.json()
                session_id = session["session_id"]
                print(f"Created session: {session_id}")
                
                # Test session metrics
                metrics_response = await client.get(f"{BASE_URL}/analytics/sessions/{session_id}/metrics")
                print(f"Session metrics: {metrics_response.status_code}")
                if metrics_response.status_code == 200:
                    metrics = metrics_response.json()
                    print(f"Metrics response: {json.dumps(metrics, indent=2)}")
                else:
                    print(f"Session metrics failed: {metrics_response.text}")
            else:
                print(f"Failed to create session: {session_response.text}")
                
        except Exception as e:
            print(f"Session metrics test error: {e}")
        
        # Test trends endpoint
        try:
            response = await client.get(f"{BASE_URL}/analytics/trends?days=30")
            print(f"Trends: {response.status_code}")
            if response.status_code == 200:
                trends = response.json()
                print(f"Trends response: {json.dumps(trends, indent=2)}")
            else:
                print(f"Trends failed: {response.text}")
        except Exception as e:
            print(f"Trends test error: {e}")
        
        print("Analytics endpoints test completed!")

if __name__ == "__main__":
    asyncio.run(test_analytics_endpoints())