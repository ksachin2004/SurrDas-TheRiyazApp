"""
API endpoints for riyaz session management.

Provides CRUD operations for practice sessions with proper validation and error handling.
Implements the core session logging functionality for the Riyaz Tracker system.
"""

import uuid
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from ..core import get_logger
from ..database import RiyazSession, get_database_session
from .schemas import (
    ErrorResponse,
    SessionCreateRequest,
    SessionListResponse,
    SessionResponse,
    SessionSummaryResponse,
)

logger = get_logger("api.sessions")
router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("/", response_model=SessionResponse, status_code=201)
async def create_session(
    session_data: SessionCreateRequest,
    db: Session = Depends(get_database_session),
) -> SessionResponse:
    """
    Create a new riyaz practice session.
    
    Args:
        session_data: Session creation data
        db: Database session
        
    Returns:
        Created session data
        
    Raises:
        HTTPException: If session creation fails
    """
    try:
        # Create new session instance
        new_session = RiyazSession(
            date=session_data.date,
            start_time=session_data.start_time,
            duration_minutes=session_data.duration_minutes,
            raga=session_data.raga,
            practice_type=session_data.practice_type,
            reference_sa_hz=session_data.reference_sa_hz,
            self_assessed_quality=session_data.self_assessed_quality,
            fatigue_level=session_data.fatigue_level,
            mood=session_data.mood,
            practice_location=session_data.practice_location,
            notes=session_data.notes,
            goals_for_session=session_data.goals_for_session,
            achievements_noted=session_data.achievements_noted,
            challenges_faced=session_data.challenges_faced,
        )
        
        # Save to database
        db.add(new_session)
        db.commit()
        db.refresh(new_session)
        
        logger.info(
            f"Created new session: {new_session.session_id} "
            f"(raga: {new_session.raga}, duration: {new_session.duration_minutes}min)",
            extra={"session_id": str(new_session.session_id)}
        )
        
        return SessionResponse.from_orm(new_session)
        
    except Exception as e:
        db.rollback()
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
    practice_type: Optional[str] = Query(None, description="Filter by practice type"),
    db: Session = Depends(get_database_session),
) -> SessionListResponse:
    """
    List riyaz sessions with pagination and filtering.
    
    Args:
        page: Page number (1-based)
        page_size: Number of items per page
        raga: Optional raga filter
        practice_type: Optional practice type filter
        db: Database session
        
    Returns:
        Paginated list of sessions
    """
    try:
        # Build query with filters
        query = db.query(RiyazSession)
        
        if raga:
            query = query.filter(RiyazSession.raga.ilike(f"%{raga}%"))
        
        if practice_type:
            query = query.filter(RiyazSession.practice_type == practice_type)
        
        # Get total count for pagination
        total_count = query.count()
        
        # Apply pagination and ordering
        sessions = (
            query.order_by(desc(RiyazSession.date), desc(RiyazSession.start_time))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        
        # Calculate pagination info
        has_next = (page * page_size) < total_count
        has_previous = page > 1
        
        logger.info(
            f"Retrieved {len(sessions)} sessions (page {page}, total: {total_count})"
        )
        
        return SessionListResponse(
            sessions=[SessionResponse.from_orm(session) for session in sessions],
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
    db: Session = Depends(get_database_session),
) -> SessionResponse:
    """
    Get a specific riyaz session by ID.
    
    Args:
        session_id: Session UUID
        db: Database session
        
    Returns:
        Session data
        
    Raises:
        HTTPException: If session not found
    """
    try:
        session = db.query(RiyazSession).filter(
            RiyazSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        logger.info(
            f"Retrieved session: {session_id}",
            extra={"session_id": str(session_id)}
        )
        
        return SessionResponse.from_orm(session)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve session: {str(e)}"
        )


@router.get("/summary/stats", response_model=SessionSummaryResponse)
async def get_session_summary(
    days: int = Query(30, ge=1, le=365, description="Number of days to include"),
    db: Session = Depends(get_database_session),
) -> SessionSummaryResponse:
    """
    Get practice session summary statistics.
    
    Args:
        days: Number of days to include in summary
        db: Database session
        
    Returns:
        Summary statistics
    """
    try:
        # Calculate date range
        end_date = datetime.now()
        start_date = datetime(
            end_date.year, end_date.month, end_date.day
        ) - timedelta(days=days)
        
        # Query sessions in date range
        sessions_query = db.query(RiyazSession).filter(
            RiyazSession.date >= start_date,
            RiyazSession.date <= end_date
        )
        
        sessions = sessions_query.all()
        
        if not sessions:
            return SessionSummaryResponse(
                total_sessions=0,
                total_practice_minutes=0,
                average_session_duration=0.0,
                most_practiced_raga="",
                average_quality_score=0.0,
                practice_streak_days=0,
                last_session_date=None,
            )
        
        # Calculate statistics
        total_sessions = len(sessions)
        total_minutes = sum(s.duration_minutes for s in sessions)
        avg_duration = total_minutes / total_sessions if total_sessions > 0 else 0.0
        
        # Find most practiced raga
        raga_counts = {}
        quality_scores = []
        
        for session in sessions:
            raga_counts[session.raga] = raga_counts.get(session.raga, 0) + 1
            quality_scores.append(session.self_assessed_quality)
        
        most_practiced_raga = max(raga_counts.items(), key=lambda x: x[1])[0] if raga_counts else ""
        avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0.0
        
        # Calculate practice streak (simplified - consecutive days with sessions)
        session_dates = sorted(set(s.date.date() for s in sessions), reverse=True)
        streak_days = 0
        
        if session_dates:
            current_date = datetime.now().date()
            for i, session_date in enumerate(session_dates):
                expected_date = current_date - timedelta(days=i)
                if session_date == expected_date:
                    streak_days += 1
                else:
                    break
        
        last_session_date = max(s.date for s in sessions) if sessions else None
        
        logger.info(f"Generated summary for {total_sessions} sessions over {days} days")
        
        return SessionSummaryResponse(
            total_sessions=total_sessions,
            total_practice_minutes=total_minutes,
            average_session_duration=avg_duration,
            most_practiced_raga=most_practiced_raga,
            average_quality_score=avg_quality,
            practice_streak_days=streak_days,
            last_session_date=last_session_date,
        )
        
    except Exception as e:
        logger.error(f"Failed to generate session summary: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate summary: {str(e)}"
        )