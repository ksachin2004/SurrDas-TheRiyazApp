"""
Schema-free audio API endpoints.

Provides audio management endpoints without Pydantic schemas,
using manual validation to avoid recursion issues.
"""

import uuid
from typing import Dict, List

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ..core.logging_free import get_logger
from ..services.audio_service_free import AudioServiceFree
from .schemas_free import (
    ValidationError,
    format_audio_response,
    format_error_response,
    validate_uuid_string,
)

logger = get_logger("api.audio_free")

router = APIRouter(prefix="/api/audio", tags=["audio"])


@router.post("/upload/{session_id}", status_code=201)
async def upload_audio(
    session_id: str,
    file: UploadFile = File(...),
    take_number: int = Form(1),
) -> Dict:
    """
    Upload an audio recording for a session.
    
    Args:
        session_id: UUID of the session
        file: Audio file to upload
        take_number: Take number for this recording
        
    Returns:
        Upload confirmation with recording metadata
    """
    try:
        # Validate UUID
        session_uuid = validate_uuid_string(session_id, "session_id")
        
        # Validate take number
        if take_number < 1:
            raise ValidationError("take_number", "Take number must be positive")
        
        # Validate file
        if not file.filename:
            raise ValidationError("file", "No file provided")
        
        # Upload using service
        audio_service = AudioServiceFree()
        result = await audio_service.upload_audio(
            session_id=session_uuid,
            file=file,
            take_number=take_number
        )
        
        # Format response
        response = {
            "recording_id": str(result["recording_id"]),
            "session_id": str(result["session_id"]),
            "take_number": result["take_number"],
            "duration_seconds": result["duration_seconds"],
            "file_size_bytes": result["file_size_bytes"],
            "message": "Audio uploaded successfully"
        }
        
        logger.info(f"Uploaded audio {response['recording_id']} for session {session_id}")
        return response
        
    except ValidationError as e:
        logger.warning(f"Validation error uploading audio: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except Exception as e:
        logger.error(f"Error uploading audio for session {session_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to upload audio")
        )


@router.get("/{recording_id}")
async def get_audio_recording(recording_id: str) -> Dict:
    """
    Get audio recording metadata.
    
    Args:
        recording_id: UUID of the recording
        
    Returns:
        Recording metadata
    """
    try:
        # Validate UUID
        recording_uuid = validate_uuid_string(recording_id, "recording_id")
        
        # Get recording using service
        audio_service = AudioServiceFree()
        recording = await audio_service.get_recording(recording_uuid)
        
        if not recording:
            raise HTTPException(
                status_code=404,
                detail=format_error_response("NotFound", f"Recording {recording_id} not found")
            )
        
        # Format response
        response_data = format_audio_response(recording)
        
        return response_data
        
    except ValidationError as e:
        logger.warning(f"Validation error getting recording: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting recording {recording_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get recording")
        )


@router.get("/session/{session_id}")
async def list_session_recordings(session_id: str) -> Dict:
    """
    List all audio recordings for a session.
    
    Args:
        session_id: UUID of the session
        
    Returns:
        List of recordings for the session
    """
    try:
        # Validate UUID
        session_uuid = validate_uuid_string(session_id, "session_id")
        
        # Get recordings using service
        audio_service = AudioServiceFree()
        recordings = await audio_service.list_session_recordings(session_uuid)
        
        # Format response
        formatted_recordings = [format_audio_response(recording) for recording in recordings]
        
        response = {
            "recordings": formatted_recordings,
            "total_count": len(formatted_recordings),
            "session_id": session_id
        }
        
        return response
        
    except ValidationError as e:
        logger.warning(f"Validation error listing recordings: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except Exception as e:
        logger.error(f"Error listing recordings for session {session_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to list recordings")
        )


@router.delete("/{recording_id}", status_code=204)
async def delete_audio_recording(recording_id: str):
    """
    Delete an audio recording.
    
    Args:
        recording_id: UUID of the recording
    """
    try:
        # Validate UUID
        recording_uuid = validate_uuid_string(recording_id, "recording_id")
        
        # Delete recording using service
        audio_service = AudioServiceFree()
        deleted = await audio_service.delete_recording(recording_uuid)
        
        if not deleted:
            raise HTTPException(
                status_code=404,
                detail=format_error_response("NotFound", f"Recording {recording_id} not found")
            )
        
        logger.info(f"Deleted recording {recording_id}")
        
    except ValidationError as e:
        logger.warning(f"Validation error deleting recording: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting recording {recording_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to delete recording")
        )


@router.get("/{recording_id}/metadata")
async def get_audio_metadata(recording_id: str) -> Dict:
    """
    Get detailed audio metadata including integrity verification.
    
    Args:
        recording_id: UUID of the recording
        
    Returns:
        Detailed recording metadata
    """
    try:
        # Validate UUID
        recording_uuid = validate_uuid_string(recording_id, "recording_id")
        
        # Get metadata using service
        audio_service = AudioServiceFree()
        metadata = await audio_service.get_recording_metadata(recording_uuid)
        
        if not metadata:
            raise HTTPException(
                status_code=404,
                detail=format_error_response("NotFound", f"Recording {recording_id} not found")
            )
        
        # Format response
        response_data = format_audio_response(metadata)
        
        return response_data
        
    except ValidationError as e:
        logger.warning(f"Validation error getting metadata: {e}")
        raise HTTPException(
            status_code=422,
            detail=format_error_response("ValidationError", str(e))
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting metadata for recording {recording_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=format_error_response("InternalServerError", "Failed to get metadata")
        )