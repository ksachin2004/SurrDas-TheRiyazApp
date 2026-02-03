"""
API layer for Riyaz Tracker.

Provides REST endpoints for session management, audio handling, and system health monitoring.
"""

from .analytics import router as analytics_router
from .audio import router as audio_router
from .health import router as health_router
from .sessions import router as sessions_router

__all__ = ["analytics_router", "audio_router", "health_router", "sessions_router"]