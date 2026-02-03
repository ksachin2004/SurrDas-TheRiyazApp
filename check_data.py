#!/usr/bin/env python3
"""
Check existing data in the database to see what's causing the datetime parsing issue.
"""

import sqlite3
from pathlib import Path

# Connect to database
db_path = Path("data/database/riyaz_tracker.db")
if not db_path.exists():
    print("Database file does not exist")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get all sessions
cursor.execute("SELECT session_id, date, start_time, created_at FROM riyaz_sessions")
sessions = cursor.fetchall()

print(f"Found {len(sessions)} sessions:")
for session in sessions:
    print(f"  ID: {session[0]}")
    print(f"  Date: {session[1]} (type: {type(session[1])})")
    print(f"  Start time: {session[2]} (type: {type(session[2])})")
    print(f"  Created at: {session[3]} (type: {type(session[3])})")
    print("  ---")

conn.close()