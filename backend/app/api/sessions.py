"""
Session management API endpoints for Riyaz Tracker.

Handles CRUD operations for practice sessions with proper validation,
error handling, and response formatting. Uses service layer for business logic.
"""

import uuid
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..core import get_logger
from ..database.connection import get_database_session
from ..services.session_service import SessionService
from .schemas import (
    ErrorResponse,
    SessionCreate,
    SessionListResponse,
    SessionResponse,
    SessionSummaryStats,
    SessionUpdate,
)

logger = get_logger("api.sessions")
router = APIRouter(prefix="/sessions", tags=["sessions"])


def get_session_service(db: Session = Depends(get_database_session)) -> SessionService:
    """Dependency to get session service."""
    return SessionService(db)


@router.post("/", response_model=SessionResponse, status_code=201)
async def create_session(
    session_data: SessionCreate,
    session_service: SessionService = Depends(get_session_service),
) -> SessionResponse:
    """
    Create a new riyaz practice session.
    
    Args:
        session_data: Session creation data
        session_service: Session service dependency
        
    Returns:
        Created session data
        
    Raises:
        HTTPException: If session creation fails
    """
    try:
        return session_service.create_session(session_data)
        
    except ValueError as e:
        logger.warning(f"Session creation validation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to create session: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to create session: {str(e)}"
        )


@router.get("/", response_model=SessionListResponse)
async def list_sessions(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    raga: Optional[str] = Query(None, description="Filter by raga"),
    start_date: Optional[date] = Query(None, description="Filter start date"),
    end_date: Optional[date] = Query(None, description="Filter end date"),
    session_service: SessionService = Depends(get_session_service),
) -> SessionListResponse:
    """
    List riyaz sessions with pagination and filtering.
    
    Args:
        page: Page number (1-based)
        page_size: Number of items per page
        raga: Optional raga filter
        start_date: Optional start date filter
        end_date: Optional end date filter
        session_service: Session service dependency
        
    Returns:
        Paginated list of sessions
    """
    try:
        skip = (page - 1) * page_size
        sessions = session_service.get_sessions(
            skip=skip,
            limit=page_size,
            raga=raga,
            start_date=start_date,
            end_date=end_date
        )
        
        # For now, we'll use a simple count - in production this should be optimized
        total_count = len(sessions) if len(sessions) < page_size else (page * page_size) + 1
        
        # Calculate pagination info
        has_next = len(sessions) == page_size
        has_previous = page > 1
        
        logger.info(
            f"Retrieved {len(sessions)} sessions (page {page}, filters: raga={raga}, "
            f"start_date={start_date}, end_date={end_date})"
        )
        
        return SessionListResponse(
            sessions=sessions,
            total_count=total_count,
            page=page,
            page_size=page_size,
            has_next=has_next,
            has_previous=has_previous,
        )
        
    except Exception as e:
        logger.error(f"Failed to list sessions: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve sessions: {str(e)}"
        )


@router.get("/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: uuid.UUID,
    session_service: SessionService = Depends(get_session_service),
) -> SessionResponse:
    """
    Get a specific riyaz session by ID.
    
    Args:
        session_id: Session UUID
        session_service: Session service dependency
        
    Returns:
        Session data
        
    Raises:
        HTTPException: If session not found
    """
    try:
        session = session_service.get_session(session_id)
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        logger.info(
            f"Retrieved session: {session_id}",
            extra={"session_id": str(session_id)}
        )
        
        return session
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve session: {str(e)}"
        )


@router.put("/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: uuid.UUID,
    session_update: SessionUpdate,
    session_service: SessionService = Depends(get_session_service),
) -> SessionResponse:
    """
    Update a riyaz session.
    
    Args:
        session_id: Session UUID
        session_update: Session update data
        session_service: Session service dependency
        
    Returns:
        Updated session data
        
    Raises:
        HTTPException: If session not found or update fails
    """
    try:
        updated_session = session_service.update_session(session_id, session_update)
        
        if not updated_session:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        logger.info(
            f"Updated session: {session_id}",
            extra={"session_id": str(session_id)}
        )
        
        return updated_session
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning(f"Session update validation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update session: {str(e)}"
        )


@router.delete("/{session_id}", status_code=204)
async def delete_session(
    session_id: uuid.UUID,
    session_service: SessionService = Depends(get_session_service),
) -> None:
    """
    Delete a riyaz session.
    
    Args:
        session_id: Session UUID
        session_service: Session service dependency
        
    Raises:
        HTTPException: If session not found or deletion fails
    """
    try:
        success = session_service.delete_session(session_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        logger.info(
            f"Deleted session: {session_id}",
            extra={"session_id": str(session_id)}
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning(f"Session deletion validation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to delete session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete session: {str(e)}"
        )


@router.get("/summary/stats", response_model=SessionSummaryStats)
async def get_session_summary(
    days: int = Query(30, ge=1, le=365, description="Number of days to include"),
    session_service: SessionService = Depends(get_session_service),
) -> SessionSummaryStats:
    """
    Get practice session summary statistics.
    
    Args:
        days: Number of days to include in summary
        session_service: Session service dependency
        
    Returns:
        Summary statistics
    """
    try:
        stats = session_service.get_practice_statistics(days)
        
        logger.info(f"Generated summary for {days} days")
        
        return SessionSummaryStats(**stats)
        
    except Exception as e:
        logger.error(f"Failed to generate session summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate summary: {str(e)}"
        )