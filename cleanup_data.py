#!/usr/bin/env python3
"""
Clean up bad data in the database that has datetime strings in the date field.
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

# Delete sessions with bad date format (contains time)
cursor.execute("DELETE FROM riyaz_sessions WHERE date LIKE '% %'")
deleted_count = cursor.rowcount

print(f"Deleted {deleted_count} sessions with bad date format")

# Commit changes
conn.commit()

# Verify remaining sessions
cursor.execute("SELECT session_id, date, start_time FROM riyaz_sessions")
sessions = cursor.fetchall()

print(f"Remaining {len(sessions)} sessions:")
for session in sessions:
    print(f"  ID: {session[0][:8]}... Date: {session[1]}")

conn.close()