"""
Application lifecycle management for Riyaz Tracker.

Handles startup and shutdown procedures, database initialization,
and system validation during application lifecycle.
"""

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from sqlalchemy import text

from ..database import Base, engine, get_session


def initialize_database() -> None:
    """
    Initialize database schema and create tables.
    
    Creates all tables defined in models and ensures database is ready for use.
    """
    try:
        print("Initializing database schema...")
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        
        # Verify database is working
        with get_session() as session:
            session.execute(text("SELECT 1"))
        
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
        
        # Get database URL from environment
        database_url = os.getenv("DATABASE_URL", "sqlite:///./data/database/riyaz_tracker.db")
        
        if not database_url:
            raise ValueError("DATABASE_URL is required")
        
        print("Configuration validation completed successfully")
        
    except Exception as e:
        print(f"Configuration validation failed: {e}")
        raise


async def startup_sequence() -> None:
    """
    Execute complete application startup sequence.
    
    Performs all necessary initialization steps in correct order.
    """
    app_name = os.getenv("APP_NAME", "Riyaz Tracker")
    app_version = os.getenv("APP_VERSION", "1.0.0")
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
        # Close database connections
        engine.dispose()
        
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