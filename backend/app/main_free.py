"""
Schema-free FastAPI application for Riyaz Tracker.

Entry point for the backend API server without Pydantic schemas,
using manual validation to avoid recursion issues.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.analytics_free import router as analytics_router
from .api.audio_free import router as audio_router
from .api.health_free import router as health_router
from .api.sessions_free import router as sessions_router
from .api.schemas_free import format_error_response
from .core.logging_free import get_logger, settings
from .core.lifecycle_free import lifespan

logger = get_logger("main_free")


def create_application() -> FastAPI:
    """
    Create and configure the schema-free FastAPI application.
    
    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title=f"{settings.app_name} (Schema-Free)",
        version=settings.app_version,
        description="Local-first analytical companion for Indian classical music practice (Schema-Free Mode)",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
    )
    
    # Configure CORS for local development
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
    )
    
    # Register schema-free routers
    app.include_router(health_router)
    app.include_router(sessions_router)
    app.include_router(audio_router)
    app.include_router(analytics_router)
    
    return app


# Create application instance
app = create_application()


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """
    Handle HTTP exceptions with consistent error format.
    
    Args:
        request: FastAPI request object
        exc: HTTP exception
        
    Returns:
        JSON error response
    """
    logger.warning(
        f"HTTP {exc.status_code} error on {request.method} {request.url.path}: {exc.detail}"
    )
    
    # If detail is already formatted, use it directly
    if isinstance(exc.detail, dict):
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.detail,
        )
    
    # Otherwise format it
    error_response = format_error_response(
        error_type="HTTPException",
        message=exc.detail,
        details={"status_code": exc.status_code, "path": str(request.url.path)},
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response,
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Handle unexpected exceptions with consistent error format.
    
    Args:
        request: FastAPI request object
        exc: Unhandled exception
        
    Returns:
        JSON error response
    """
    logger.error(
        f"Unhandled exception on {request.method} {request.url.path}: {exc}",
        exc_info=True
    )
    
    error_response = format_error_response(
        error_type="InternalServerError",
        message="An unexpected error occurred" if not settings.debug else str(exc),
        details={"path": str(request.url.path)} if not settings.debug else {
            "path": str(request.url.path),
            "exception_type": type(exc).__name__,
            "exception_details": str(exc),
        },
    )
    
    return JSONResponse(
        status_code=500,
        content=error_response,
    )


@app.get("/")
async def root() -> dict:
    """
    Root endpoint providing basic application information.
    
    Returns:
        Application metadata
    """
    return {
        "name": f"{settings.app_name} (Schema-Free)",
        "version": settings.app_version,
        "status": "running",
        "mode": "schema-free",
        "docs_url": "/docs" if settings.debug else None,
        "description": "Running without Pydantic schemas to avoid recursion issues"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "backend.app.main_free:app",
        host="127.0.0.1",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )