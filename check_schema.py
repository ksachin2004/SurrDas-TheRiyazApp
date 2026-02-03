#!/usr/bin/env python3
"""
Check current database schema to see what columns exist.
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

# Get schema for riyaz_sessions table
cursor.execute("PRAGMA table_info(riyaz_sessions)")
columns = cursor.fetchall()

print("Current riyaz_sessions table columns:")
for col in columns:
    print(f"  {col[1]} ({col[2]}) - nullable: {not col[3]}")

print("\n" + "="*50)

# Get schema for audio_recordings table
cursor.execute("PRAGMA table_info(audio_recordings)")
columns = cursor.fetchall()

print("Current audio_recordings table columns:")
for col in columns:
    print(f"  {col[1]} ({col[2]}) - nullable: {not col[3]}")

conn.close()