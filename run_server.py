"""
Development server runner for Riyaz Tracker.

Initializes the database and starts the FastAPI development server.
"""

import subprocess
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.app.core import get_logger

logger = get_logger("server.runner")


def initialize_database():
    """Initialize database with schema and reference data."""
    logger.info("Initializing database...")
    
    try:
        # Run database initialization script
        result = subprocess.run([
            sys.executable, "scripts/database/init_db.py"
        ], check=True, capture_output=True, text=True)
        
        logger.info("Database initialization completed")
        if result.stdout:
            logger.info(f"Init output: {result.stdout}")
            
    except subprocess.CalledProcessError as e:
        logger.error(f"Database initialization failed: {e}")
        if e.stderr:
            logger.error(f"Error output: {e.stderr}")
        sys.exit(1)


def run_tests():
    """Run basic functionality tests."""
    logger.info("Running basic functionality tests...")
    
    try:
        result = subprocess.run([
            sys.executable, "test_basic_functionality.py"
        ], check=True, capture_output=True, text=True)
        
        logger.info("Basic functionality tests passed")
        if result.stdout:
            logger.info(f"Test output: {result.stdout}")
            
    except subprocess.CalledProcessError as e:
        logger.error(f"Basic functionality tests failed: {e}")
        if e.stderr:
            logger.error(f"Error output: {e.stderr}")
        sys.exit(1)


def start_server():
    """Start the FastAPI development server."""
    logger.info("Starting FastAPI development server...")
    
    try:
        # Start uvicorn server
        subprocess.run([
            sys.executable, "-m", "uvicorn",
            "backend.app.main:app",
            "--host", "127.0.0.1",
            "--port", "8000",
            "--reload",
            "--log-level", "info"
        ], check=True)
        
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except subprocess.CalledProcessError as e:
        logger.error(f"Server failed to start: {e}")
        sys.exit(1)


def main():
    """Main runner function."""
    logger.info("Starting Riyaz Tracker development server...")
    
    try:
        # Step 1: Initialize database
        initialize_database()
        
        # Step 2: Run basic tests
        run_tests()
        
        # Step 3: Start server
        logger.info("System initialization completed successfully!")
        logger.info("Starting server at http://127.0.0.1:8000")
        logger.info("API documentation available at http://127.0.0.1:8000/docs")
        start_server()
        
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()