"""
Main FastAPI application for Riyaz Tracker.

Entry point for the backend API server with proper configuration,
middleware, and route registration.
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import analytics_router, audio_router, health_router, sessions_router
from .api.schemas import ErrorResponse
from .core import get_logger, settings
from .core.lifecycle import lifespan

logger = get_logger("main")


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Local-first analytical companion for Indian classical music practice",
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
    
    # Register routers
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
    
    error_response = ErrorResponse(
        error="HTTPException",
        message=exc.detail,
        details={"status_code": exc.status_code, "path": str(request.url.path)},
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.dict(),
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
    
    error_response = ErrorResponse(
        error="InternalServerError",
        message="An unexpected error occurred" if not settings.debug else str(exc),
        details={"path": str(request.url.path)} if not settings.debug else {
            "path": str(request.url.path),
            "exception_type": type(exc).__name__,
            "exception_details": str(exc),
        },
    )
    
    return JSONResponse(
        status_code=500,
        content=error_response.dict(),
    )


@app.get("/")
async def root() -> dict:
    """
    Root endpoint providing basic application information.
    
    Returns:
        Application metadata
    """
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
        "docs_url": "/docs" if settings.debug else None,
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "backend.app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )