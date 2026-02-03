"""
Schema-free health check API endpoints.

Provides health check endpoints without Pydantic schemas,
using manual validation to avoid recursion issues.
"""

import sqlite3
from datetime import datetime
from typing import Dict

from fastapi import APIRouter

from ..core.logging_free import get_logger, settings
from .schemas_free import format_error_response

logger = get_logger("api.health_free")

router = APIRouter(prefix="/api/health", tags=["health"])


def get_database_connection():
    """Get simple database connection."""
    return sqlite3.connect("./data/database/riyaz_tracker.db")


@router.get("/")
async def health_check() -> Dict:
    """
    Basic health check endpoint.
    
    Returns:
        Health status information
    """
    try:
        # Check database connectivity
        database_connected = False
        try:
            db = get_database_connection()
            # Simple query to test connection
            cursor = db.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            database_connected = True
        except Exception as e:
            logger.warning(f"Database health check failed: {e}")
        
        # Check data directories
        import os
        data_directories_exist = all([
            os.path.exists("data/audio"),
            os.path.exists("data/database"),
            os.path.exists("data/cache"),
        ])
        
        # Determine overall status
        status = "healthy" if database_connected and data_directories_exist else "degraded"
        
        response = {
            "status": status,
            "timestamp": datetime.utcnow().isoformat(),
            "version": settings.app_version,
            "database_connected": database_connected,
            "data_directories_exist": data_directories_exist,
        }
        
        return response
        
    except Exception as e:
        logger.error(f"Error in health check: {e}", exc_info=True)
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": settings.app_version,
            "database_connected": False,
            "data_directories_exist": False,
            "error": str(e)
        }


@router.get("/detailed")
async def detailed_health_check() -> Dict:
    """
    Detailed health check with component status.
    
    Returns:
        Detailed health status information
    """
    try:
        components = {}
        
        # Database check
        try:
            db = get_database_connection()
            cursor = db.cursor()
            cursor.execute("SELECT COUNT(*) FROM sessions")
            session_count = cursor.fetchone()[0]
            cursor.close()
            
            components["database"] = {
                "status": "healthy",
                "details": {
                    "connected": True,
                    "session_count": session_count
                }
            }
        except Exception as e:
            components["database"] = {
                "status": "unhealthy",
                "details": {
                    "connected": False,
                    "error": str(e)
                }
            }
        
        # File system check
        import os
        required_dirs = [
            "data/audio/raw",
            "data/audio/cleaned",
            "data/database",
            "data/cache",
            "data/logs"
        ]
        
        missing_dirs = [d for d in required_dirs if not os.path.exists(d)]
        
        components["filesystem"] = {
            "status": "healthy" if not missing_dirs else "degraded",
            "details": {
                "required_directories": required_dirs,
                "missing_directories": missing_dirs
            }
        }
        
        # Overall status
        all_healthy = all(comp["status"] == "healthy" for comp in components.values())
        overall_status = "healthy" if all_healthy else "degraded"
        
        response = {
            "status": overall_status,
            "timestamp": datetime.utcnow().isoformat(),
            "version": settings.app_version,
            "components": components
        }
        
        return response
        
    except Exception as e:
        logger.error(f"Error in detailed health check: {e}", exc_info=True)
        return {
            "status": "unhealthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": settings.app_version,
            "error": str(e)
        }