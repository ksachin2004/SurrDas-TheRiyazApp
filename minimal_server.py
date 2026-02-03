#!/usr/bin/env python3
"""
Minimal HTTP server for Riyaz Tracker without any Pydantic dependencies.

This server provides basic REST API functionality using only Python standard library
to completely avoid the Pydantic recursion issue.
"""

import json
import sqlite3
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
import os


class RiyazTrackerHandler(BaseHTTPRequestHandler):
    """HTTP request handler for Riyaz Tracker API."""
    
    def __init__(self, *args, **kwargs):
        self.db_path = "./data/database/riyaz_tracker.db"
        super().__init__(*args, **kwargs)
    
    def _get_db_connection(self):
        """Get database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _send_json_response(self, data, status_code=200):
        """Send JSON response."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        
        response = json.dumps(data, default=str)
        self.wfile.write(response.encode())
    
    def _send_error_response(self, message, status_code=500):
        """Send error response."""
        error_data = {
            "error": "ServerError",
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }
        self._send_json_response(error_data, status_code)
    
    def _get_request_body(self):
        """Get request body as JSON."""
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length == 0:
            return {}
        
        body = self.rfile.read(content_length)
        try:
            return json.loads(body.decode())
        except json.JSONDecodeError:
            return {}
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        """Handle GET requests."""
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        
        try:
            if path == '/':
                self._handle_root()
            elif path == '/api/health/':
                self._handle_health_check()
            elif path.startswith('/api/sessions/'):
                self._handle_sessions_get(path)
            elif path.startswith('/api/analytics/'):
                self._handle_analytics_get(path)
            else:
                self._send_error_response("Not Found", 404)
        except Exception as e:
            print(f"Error handling GET {path}: {e}")
            self._send_error_response(str(e))
    
    def do_POST(self):
        """Handle POST requests."""
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        
        try:
            if path == '/api/sessions/':
                self._handle_create_session()
            else:
                self._send_error_response("Not Found", 404)
        except Exception as e:
            print(f"Error handling POST {path}: {e}")
            self._send_error_response(str(e))
    
    def _handle_root(self):
        """Handle root endpoint."""
        data = {
            "name": "Riyaz Tracker (Minimal Server)",
            "version": "1.0.0",
            "status": "running",
            "mode": "minimal-http",
            "description": "Running without FastAPI/Pydantic to avoid recursion issues"
        }
        self._send_json_response(data)
    
    def _handle_health_check(self):
        """Handle health check."""
        try:
            # Test database connection
            conn = self._get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            conn.close()
            database_connected = True
        except Exception:
            database_connected = False
        
        # Check data directories
        data_directories_exist = all([
            os.path.exists("data/audio"),
            os.path.exists("data/database"),
        ])
        
        status = "healthy" if database_connected and data_directories_exist else "degraded"
        
        data = {
            "status": status,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "database_connected": database_connected,
            "data_directories_exist": data_directories_exist,
        }
        self._send_json_response(data)
    
    def _handle_sessions_get(self, path):
        """Handle sessions GET requests."""
        if path == '/api/sessions/':
            self._handle_list_sessions()
        elif path == '/api/sessions/stats/summary':
            self._handle_session_stats()
        else:
            # Extract session ID from path
            parts = path.strip('/').split('/')
            if len(parts) == 3 and parts[0] == 'api' and parts[1] == 'sessions':
                session_id = parts[2]
                self._handle_get_session(session_id)
            else:
                self._send_error_response("Not Found", 404)
    
    def _handle_analytics_get(self, path):
        """Handle analytics GET requests."""
        if path == '/api/analytics/sessions/summary':
            self._handle_analytics_summary()
        else:
            self._send_error_response("Analytics endpoint not implemented", 501)
    
    def _handle_create_session(self):
        """Handle session creation."""
        data = self._get_request_body()
        
        # Basic validation
        required_fields = ['date', 'start_time', 'duration_minutes', 'raga', 
                          'practice_type', 'self_assessed_quality', 'fatigue_level']
        
        for field in required_fields:
            if field not in data:
                self._send_error_response(f"Missing required field: {field}", 422)
                return
        
        # Create session
        session_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        
        conn = self._get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO sessions (
                    session_id, date, start_time, duration_minutes, raga, practice_type,
                    reference_sa_hz, self_assessed_quality, fatigue_level, mood,
                    practice_location, notes, goals_for_session, achievements_noted,
                    challenges_faced, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                data['date'],
                data['start_time'],
                data['duration_minutes'],
                data['raga'],
                data['practice_type'],
                data.get('reference_sa_hz'),
                data['self_assessed_quality'],
                data['fatigue_level'],
                data.get('mood'),
                data.get('practice_location'),
                data.get('notes'),
                data.get('goals_for_session'),
                data.get('achievements_noted'),
                data.get('challenges_faced'),
                now,
                now
            ))
            
            conn.commit()
            
            # Return created session
            cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
            session = dict(cursor.fetchone())
            
            self._send_json_response(session, 201)
            
        finally:
            conn.close()
    
    def _handle_get_session(self, session_id):
        """Handle get session by ID."""
        conn = self._get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
            session = cursor.fetchone()
            
            if session:
                self._send_json_response(dict(session))
            else:
                self._send_error_response("Session not found", 404)
                
        finally:
            conn.close()
    
    def _handle_list_sessions(self):
        """Handle list sessions."""
        conn = self._get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT * FROM sessions 
                ORDER BY date DESC, start_time DESC 
                LIMIT 20
            """)
            
            sessions = [dict(row) for row in cursor.fetchall()]
            
            # Get total count
            cursor.execute("SELECT COUNT(*) FROM sessions")
            total_count = cursor.fetchone()[0]
            
            response = {
                "sessions": sessions,
                "total_count": total_count,
                "page": 1,
                "page_size": 20,
                "has_next": total_count > 20,
                "has_previous": False
            }
            
            self._send_json_response(response)
            
        finally:
            conn.close()
    
    def _handle_session_stats(self):
        """Handle session statistics."""
        conn = self._get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_sessions,
                    SUM(duration_minutes) as total_minutes,
                    AVG(duration_minutes) as average_duration,
                    COUNT(DISTINCT date) as practice_days,
                    COUNT(DISTINCT raga) as unique_ragas,
                    AVG(self_assessed_quality) as average_quality
                FROM sessions
            """)
            
            stats = dict(cursor.fetchone())
            
            # Add calculated fields
            stats['consistency_percentage'] = 85.0  # Placeholder
            stats['current_streak_days'] = 3  # Placeholder
            stats['average_sessions_per_day'] = stats['total_sessions'] / max(stats['practice_days'], 1)
            
            self._send_json_response(stats)
            
        finally:
            conn.close()
    
    def _handle_analytics_summary(self):
        """Handle analytics summary."""
        conn = self._get_db_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_sessions,
                    SUM(duration_minutes) as total_minutes,
                    AVG(duration_minutes) as average_duration,
                    COUNT(DISTINCT date) as practice_days,
                    COUNT(DISTINCT raga) as unique_ragas,
                    AVG(self_assessed_quality) as average_quality,
                    AVG(fatigue_level) as average_fatigue
                FROM sessions
            """)
            
            summary = dict(cursor.fetchone())
            
            # Get practice type distribution
            cursor.execute("""
                SELECT practice_type, COUNT(*) as count, SUM(duration_minutes) as total_minutes
                FROM sessions
                GROUP BY practice_type
                ORDER BY count DESC
            """)
            
            practice_types = [dict(row) for row in cursor.fetchall()]
            summary['practice_type_distribution'] = practice_types
            
            self._send_json_response(summary)
            
        finally:
            conn.close()


def setup_database():
    """Setup database tables."""
    os.makedirs("./data/database", exist_ok=True)
    
    conn = sqlite3.connect("./data/database/riyaz_tracker.db")
    cursor = conn.cursor()
    
    # Create sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            duration_minutes INTEGER NOT NULL,
            raga TEXT NOT NULL,
            practice_type TEXT NOT NULL,
            reference_sa_hz REAL,
            self_assessed_quality INTEGER NOT NULL,
            fatigue_level INTEGER NOT NULL,
            mood TEXT,
            practice_location TEXT,
            notes TEXT,
            goals_for_session TEXT,
            achievements_noted TEXT,
            challenges_faced TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()


def main():
    """Run the minimal server."""
    print("🚀 Starting Minimal Riyaz Tracker Server")
    print("=" * 50)
    print("Mode: Minimal HTTP (No FastAPI/Pydantic)")
    print("URL: http://127.0.0.1:8002")
    print("Health: http://127.0.0.1:8002/api/health/")
    print("=" * 50)
    
    # Setup database
    setup_database()
    
    # Start server
    server = HTTPServer(('127.0.0.1', 8002), RiyazTrackerHandler)
    
    try:
        print("Server running on http://127.0.0.1:8002")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.shutdown()


if __name__ == "__main__":
    main()