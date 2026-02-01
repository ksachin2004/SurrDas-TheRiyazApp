"""
Database connection and session management for Riyaz Tracker.

Provides SQLAlchemy engine, session factory, and connection lifecycle management.
Ensures proper database initialization and connection handling.
"""

import os
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def _enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
    """Enable foreign key constraints for SQLite connections."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_database_engine() -> Engine:
    """
    Create and configure the database engine.
    
    Returns:
        Configured SQLAlchemy engine
    """
    # Get database URL from environment or use default
    database_url = os.getenv("DATABASE_URL", "sqlite:///./data/database/riyaz_tracker.db")
    
    # Ensure database directory exists
    if database_url.startswith("sqlite"):
        db_path = database_url.replace("sqlite:///", "")
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
    
    # Create engine with SQLite-specific configuration
    engine = create_engine(
        database_url,
        # SQLite-specific settings for local file database
        poolclass=StaticPool,
        connect_args={
            "check_same_thread": False,  # Allow multiple threads
            "timeout": 30,  # Connection timeout in seconds
        },
        echo=os.getenv("DEBUG", "false").lower() == "true",  # Log SQL queries in debug mode
        future=True,  # Use SQLAlchemy 2.0 style
    )
    
    # Enable foreign key constraints for SQLite
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    
    print(f"Database engine created: {database_url}")
    return engine


# Global engine and session factory
engine = create_database_engine()
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_database_session() -> Generator[Session, None, None]:
    """
    Dependency function to get database session.
    
    Yields:
        Database session that is automatically closed after use
    """
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    Context manager for database sessions.
    
    Yields:
        Database session with automatic transaction management
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def test_database_connection() -> bool:
    """
    Test database connectivity.
    
    Returns:
        True if connection successful, False otherwise
    """
    try:
        with get_session() as session:
            # Simple query to test connection
            session.execute("SELECT 1")
            print("Database connection test successful")
            return True
    except Exception as e:
        print(f"Database connection test failed: {e}")
        return False