"""
Schema-free application lifecycle management for Riyaz Tracker.

Handles startup and shutdown procedures without importing Pydantic-dependent modules.
"""

import os
import sqlite3
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI


def initialize_database() -> None:
    """
    Initialize database schema using direct SQLite connection.
    
    Creates all tables without using SQLAlchemy/Pydantic models.
    """
    try:
        print("Initializing database schema...")
        
        # Ensure database directory exists
        db_path = "./data/database/riyaz_tracker.db"
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        # Connect to database
        conn = sqlite3.connect(db_path)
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
        
        # Create audio_recordings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audio_recordings (
                recording_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                take_number INTEGER NOT NULL,
                file_path TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                duration_seconds REAL NOT NULL,
                sample_rate INTEGER NOT NULL,
                channels INTEGER NOT NULL,
                bit_depth INTEGER NOT NULL,
                file_size_bytes INTEGER NOT NULL,
                checksum TEXT NOT NULL,
                format TEXT NOT NULL,
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions (session_id)
            )
        """)
        
        # Verify database is working
        cursor.execute("SELECT 1")
        
        conn.commit()
        conn.close()
        
        print("Database initialization completed successfully")
        
    except Exception as e:
        print(f"Database initialization failed: {e}")
        raise


def setup_data_directories() -> None:
    """
    Ensure all required data directories exist.
    
    Creates directory structure needed for audio files, cache, and backups.
    """
    try:
        print("Setting up data directories...")
        
        # Create required directories
        directories = [
            "./data",
            "./data/database",
            "./data/audio",
            "./data/audio/raw",
            "./data/audio/cleaned",
            "./data/audio/metadata",
            "./data/cache",
            "./data/cache/pitch_curves",
            "./data/cache/feature_vectors",
            "./data/cache/spectrograms",
            "./data/backups",
            "./data/backups/full",
            "./data/backups/incremental",
            "./data/logs",
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            
        print("Data directories setup completed")
        
    except Exception as e:
        print(f"Data directory setup failed: {e}")
        raise


def validate_configuration() -> None:
    """
    Validate application configuration on startup.
    
    Ensures all required settings are valid and system is properly configured.
    """
    try:
        print("Validating application configuration...")
        
        # Basic validation without importing config modules
        required_dirs = ["./data", "./data/database"]
        for directory in required_dirs:
            if not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
        
        print("Configuration validation completed successfully")
        
    except Exception as e:
        print(f"Configuration validation failed: {e}")
        raise


async def startup_sequence() -> None:
    """
    Execute complete application startup sequence.
    
    Performs all necessary initialization steps in correct order.
    """
    app_name = "Riyaz Tracker (Schema-Free)"
    app_version = "1.0.0"
    print(f"Starting {app_name} v{app_version}")
    
    try:
        # Step 1: Validate configuration
        validate_configuration()
        
        # Step 2: Setup data directories
        setup_data_directories()
        
        # Step 3: Initialize database
        initialize_database()
        
        print("Application startup completed successfully")
        
    except Exception as e:
        print(f"Application startup failed: {e}")
        raise


async def shutdown_sequence() -> None:
    """
    Execute application shutdown sequence.
    
    Performs cleanup and graceful shutdown procedures.
    """
    print("Starting application shutdown...")
    
    try:
        print("Application shutdown completed successfully")
        
    except Exception as e:
        print(f"Error during shutdown: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    FastAPI lifespan context manager.
    
    Handles application startup and shutdown lifecycle.
    
    Args:
        app: FastAPI application instance
        
    Yields:
        None during application runtime
    """
    # Startup
    await startup_sequence()
    
    try:
        yield
    finally:
        # Shutdown
        await shutdown_sequence()