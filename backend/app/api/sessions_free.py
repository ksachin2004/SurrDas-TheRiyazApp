"""
Schema-free sessions API endpoints.

Provides session management endpoints without Pydantic schemas,
using manual validation to avoid recursion issues.
"""

import uuid
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, Request

from ..core.logging_free import get_logger
from ..services.session_service_free import SessionServiceFree
from .schemas_free import (
    ValidationError,
    format_error_response,
    format_session_response,
    validate_session_create,
    validate_session_update,
    validate_uuid_string,
)

logger = get_logger("api.sessions_free")

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("/", status_code=201)
async def create_session(request: Request) -> Dict:
    """
    Create a new riyaz session.
    
    Returns:
        Created session data
    """
    try:
        # Get JSON data from request
        data = await request.json()
        
        # Validate input data
        validated_data = validate_session_create(data)
        
        # Create session using service
        session_service = SessionServiceFree()
        session = await session_service.create_session(validated_data)
        
        # Format response
        response_data = format_session_response(session)
        
        logger.info(f"Created session {response_data['session_id']}")
        return response_data
        
    except ValidationError as e:
        logger.warning(f"Validation error creating session: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except Exception as e:
        logger.error(f"Error creating session: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to create session")
        )


@router.get("/{session_id}")
async def get_session(session_id: str) -> Dict:
    """
    Get a specific riyaz session by ID.
    
    Args:
        session_id: UUID of the session
        
    Returns:
        Session data
    """
    try:
        # Validate UUID
        session_uuid = validate_uuid_string(session_id, "session_id")
        
        # Get session using service
        session_service = SessionServiceFree()
        session = await session_service.get_session(session_uuid)
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail=format_error_response("NotFound", f"Session {session_id} not found")
            )
        
        # Format response
        response_data = format_session_response(session)
        
        return response_data
        
    except ValidationError as e:
        logger.warning(f"Validation error getting session: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session {session_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get session")
        )


@router.put("/{session_id}")
async def update_session(session_id: str, request: Request) -> Dict:
    """
    Update a riyaz session.
    
    Args:
        session_id: UUID of the session
        
    Returns:
        Updated session data
    """
    try:
        # Validate UUID
        session_uuid = validate_uuid_string(session_id, "session_id")
        
        # Get JSON data from request
        data = await request.json()
        
        # Validate input data
        validated_data = validate_session_update(data)
        
        # Update session using service
        session_service = SessionServiceFree()
        session = await session_service.update_session(session_uuid, validated_data)
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail=format_error_response("NotFound", f"Session {session_id} not found")
            )
        
        # Format response
        response_data = format_session_response(session)
        
        logger.info(f"Updated session {session_id}")
        return response_data
        
    except ValidationError as e:
        logger.warning(f"Validation error updating session: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating session {session_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to update session")
        )


@router.delete("/{session_id}", status_code=204)
async def delete_session(session_id: str):
    """
    Delete a riyaz session.
    
    Args:
        session_id: UUID of the session
    """
    try:
        # Validate UUID
        session_uuid = validate_uuid_string(session_id, "session_id")
        
        # Delete session using service
        session_service = SessionServiceFree()
        deleted = await session_service.delete_session(session_uuid)
        
        if not deleted:
            raise HTTPException(
                status_code=404,
                detail=format_error_response("NotFound", f"Session {session_id} not found")
            )
        
        logger.info(f"Deleted session {session_id}")
        
    except ValidationError as e:
        logger.warning(f"Validation error deleting session: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to delete session")
        )


@router.get("/")
async def list_sessions(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    raga: Optional[str] = Query(None, description="Filter by raga"),
    practice_type: Optional[str] = Query(None, description="Filter by practice type"),
    start_date: Optional[str] = Query(None, description="Filter from date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Filter to date (YYYY-MM-DD)"),
) -> Dict:
    """
    List riyaz sessions with pagination and filtering.
    
    Args:
        page: Page number (1-based)
        page_size: Number of items per page
        raga: Filter by raga name
        practice_type: Filter by practice type
        start_date: Filter from date (ISO format)
        end_date: Filter to date (ISO format)
        
    Returns:
        Paginated list of sessions
    """
    try:
        # Build filters
        filters = {}
        if raga:
            filters["raga"] = raga
        if practice_type:
            filters["practice_type"] = practice_type
        if start_date:
            filters["start_date"] = start_date
        if end_date:
            filters["end_date"] = end_date
        
        # Get sessions using service
        session_service = SessionServiceFree()
        result = await session_service.list_sessions(
            page=page,
            page_size=page_size,
            filters=filters
        )
        
        # Format response
        sessions = [format_session_response(session) for session in result["sessions"]]
        
        response = {
            "sessions": sessions,
            "total_count": result["total_count"],
            "page": page,
            "page_size": page_size,
            "has_next": result["has_next"],
            "has_previous": result["has_previous"]
        }
        
        return response
        
    except Exception as e:
        logger.error(f"Error listing sessions: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to list sessions")
        )


@router.get("/stats/summary")
async def get_session_stats() -> Dict:
    """
    Get session summary statistics.
    
    Returns:
        Session statistics
    """
    try:
        # Get stats using service
        session_service = SessionServiceFree()
        stats = await session_service.get_session_stats()
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting session stats: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get session stats")
        )