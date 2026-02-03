"""
Main API Router

Aggregates all API endpoints for the Riyaz Tracker system.
"""

from fastapi import APIRouter

from app.api.sessions import router as sessions_router
from app.api.analysis import router as analysis_router
from app.api.calibration import router as calibration_router
from app.api.analytics import router as analytics_router

# Create main API router
api_router = APIRouter()

# Include sub-routers
api_router.include_router(
    sessions_router,
    prefix="/sessions",
    tags=["sessions"]
)

api_router.include_router(
    analysis_router,
    prefix="/analysis",
    tags=["analysis"]
)

api_router.include_router(
    calibration_router,
    prefix="/calibration",
    tags=["calibration"]
)

api_router.include_router(
    analytics_router,
    prefix="/analytics",
    tags=["analytics"]
)
