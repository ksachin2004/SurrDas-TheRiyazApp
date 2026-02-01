"""
Health check endpoints for system monitoring.

Provides comprehensive health checks for database connectivity,
file system access, and overall system status.
"""

from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core import get_logger, settings
from ..database import get_database_session, test_database_connection
from .schemas import HealthCheckResponse

logger = get_logger("api.health")
router = APIRouter(prefix="/health", tags=["health"])


@router.get("/", response_model=HealthCheckResponse)
async def health_check(
    db: Session = Depends(get_database_session),
) -> HealthCheckResponse:
    """
    Comprehensive system health check.
    
    Verifies:
    - Database connectivity
    - Data directory accessibility
    - Configuration validity
    
    Returns:
        System health status
    """
    try:
        # Test database connection
        database_connected = test_database_connection()
        
        # Check data directories
        data_directories_exist = all([
            settings.data_root.exists(),
            settings.audio_root.exists(),
            settings.cache_root.exists(),
            settings.backup_root.exists(),
        ])
        
        # Determine overall status
        if database_connected and data_directories_exist:
            status = "healthy"
        elif database_connected:
            status = "degraded"  # Database OK but file system issues
        else:
            status = "unhealthy"  # Database issues
        
        logger.info(f"Health check completed: {status}")
        
        return HealthCheckResponse(
            status=status,
            timestamp=datetime.now(),
            version=settings.app_version,
            database_connected=database_connected,
            data_directories_exist=data_directories_exist,
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthCheckResponse(
            status="unhealthy",
            timestamp=datetime.now(),
            version=settings.app_version,
            database_connected=False,
            data_directories_exist=False,
        )


@router.get("/database", response_model=dict)
async def database_health() -> dict:
    """
    Detailed database health check.
    
    Returns:
        Database-specific health information
    """
    try:
        connected = test_database_connection()
        
        # Get database file info if using SQLite
        db_info = {}
        if settings.database_url.startswith("sqlite"):
            db_path = settings.database_url.replace("sqlite:///", "")
            db_file = Path(db_path)
            
            if db_file.exists():
                stat = db_file.stat()
                db_info = {
                    "file_exists": True,
                    "file_size_bytes": stat.st_size,
                    "last_modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                }
            else:
                db_info = {"file_exists": False}
        
        return {
            "status": "connected" if connected else "disconnected",
            "database_url": settings.database_url.split("://")[0] + "://[REDACTED]",
            "timestamp": datetime.now().isoformat(),
            **db_info,
        }
        
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }


@router.get("/storage", response_model=dict)
async def storage_health() -> dict:
    """
    Storage system health check.
    
    Returns:
        File system and storage health information
    """
    try:
        directories = {
            "data_root": settings.data_root,
            "audio_root": settings.audio_root,
            "cache_root": settings.cache_root,
            "backup_root": settings.backup_root,
        }
        
        directory_status = {}
        
        for name, path in directories.items():
            try:
                exists = path.exists()
                writable = False
                size_bytes = 0
                
                if exists:
                    # Test write access
                    test_file = path / ".health_check"
                    try:
                        test_file.write_text("test")
                        test_file.unlink()
                        writable = True
                    except Exception:
                        writable = False
                    
                    # Calculate directory size (top level only)
                    try:
                        size_bytes = sum(
                            f.stat().st_size for f in path.iterdir() if f.is_file()
                        )
                    except Exception:
                        size_bytes = 0
                
                directory_status[name] = {
                    "path": str(path),
                    "exists": exists,
                    "writable": writable,
                    "size_bytes": size_bytes,
                }
                
            except Exception as e:
                directory_status[name] = {
                    "path": str(path),
                    "error": str(e),
                }
        
        all_healthy = all(
            status.get("exists", False) and status.get("writable", False)
            for status in directory_status.values()
            if "error" not in status
        )
        
        return {
            "status": "healthy" if all_healthy else "degraded",
            "timestamp": datetime.now().isoformat(),
            "directories": directory_status,
        }
        
    except Exception as e:
        logger.error(f"Storage health check failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat(),
        }