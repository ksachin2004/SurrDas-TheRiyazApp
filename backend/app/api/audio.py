"""
Audio management API endpoints for Riyaz Tracker.

Handles audio file upload, storage, and metadata retrieval for riyaz sessions.
Uses service layer for business logic and orchestration.
"""

import tempfile
import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..audio.validation import AudioValidationError
from ..core import get_logger
from ..database.connection import get_database_session
from ..services.audio_service import AudioService
from .schemas import (
    AudioListResponse,
    AudioMetadataResponse,
    AudioRecordingResponse,
    AudioUploadResponse,
)

logger = get_logger("api.audio")
router = APIRouter(prefix="/sessions", tags=["audio"])


def get_audio_service(db: Session = Depends(get_database_session)) -> AudioService:
    """Dependency to get audio service."""
    return AudioService(db)


@router.post("/{session_id}/audio", response_model=AudioUploadResponse, status_code=201)
async def upload_audio(
    session_id: uuid.UUID,
    audio_file: UploadFile = File(...),
    audio_service: AudioService = Depends(get_audio_service),
) -> AudioUploadResponse:
    """
    Upload and store audio file for a riyaz session.
    
    Args:
        session_id: UUID of the riyaz session
        audio_file: WAV audio file upload
        audio_service: Audio service dependency
        
    Returns:
        Audio upload confirmation with metadata
        
    Raises:
        HTTPException: If upload fails or validation errors occur
    """
    try:
        # Validate file type
        if not audio_file.filename or not audio_file.filename.lower().endswith('.wav'):
            raise HTTPException(
                status_code=400,
                detail="Only WAV files are supported. Please upload a .wav file."
            )
        
        # Create temporary file for processing
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            
            try:
                # Write uploaded content to temporary file
                content = await audio_file.read()
                temp_file.write(content)
                temp_file.flush()
                
                # Process and store audio through service
                audio_recording = audio_service.process_and_store_audio(
                    session_id=session_id,
                    audio_file_path=temp_path,
                    original_filename=audio_file.filename
                )
                
                logger.info(
                    f"Audio uploaded successfully: {audio_recording.recording_id} "
                    f"(session: {session_id}, take: {audio_recording.take_number})",
                    extra={
                        "session_id": str(session_id), 
                        "recording_id": str(audio_recording.recording_id)
                    }
                )
                
                return AudioUploadResponse(
                    recording_id=audio_recording.recording_id,
                    session_id=audio_recording.session_id,
                    take_number=audio_recording.take_number,
                    duration_seconds=audio_recording.duration_seconds,
                    file_size_bytes=audio_recording.file_size_bytes,
                    message=f"Audio uploaded successfully as take {audio_recording.take_number}",
                )
                
            finally:
                # Clean up temporary file
                temp_path.unlink(missing_ok=True)
                
    except ValueError as e:
        logger.warning(f"Audio upload validation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except AudioValidationError as e:
        logger.warning(f"Audio validation failed: {e}")
        raise HTTPException(status_code=400, detail=f"Audio validation failed: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audio upload failed for session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Audio upload failed: {str(e)}"
        )


@router.get("/{session_id}/audio", response_model=AudioListResponse)
async def list_session_audio(
    session_id: uuid.UUID,
    audio_service: AudioService = Depends(get_audio_service),
) -> AudioListResponse:
    """
    List all audio recordings for a riyaz session.
    
    Args:
        session_id: UUID of the riyaz session
        audio_service: Audio service dependency
        
    Returns:
        List of audio recordings with metadata
        
    Raises:
        HTTPException: If session not found
    """
    try:
        recordings = audio_service.get_session_audio_recordings(session_id)
        
        logger.info(
            f"Retrieved {len(recordings)} audio recordings for session {session_id}",
            extra={"session_id": str(session_id)}
        )
        
        return AudioListResponse(
            recordings=[AudioRecordingResponse.model_validate(recording) for recording in recordings],
            total_count=len(recordings),
            session_id=session_id,
        )
        
    except ValueError as e:
        logger.warning(f"Session not found: {e}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to list audio for session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve audio recordings: {str(e)}"
        )


@router.get("/audio/{recording_id}/metadata", response_model=AudioMetadataResponse)
async def get_audio_metadata(
    recording_id: uuid.UUID,
    audio_service: AudioService = Depends(get_audio_service),
) -> AudioMetadataResponse:
    """
    Get detailed metadata for an audio recording.
    
    Args:
        recording_id: UUID of the audio recording
        audio_service: Audio service dependency
        
    Returns:
        Detailed audio metadata including file verification
        
    Raises:
        HTTPException: If recording not found
    """
    try:
        recording = audio_service.get_audio_recording(recording_id)
        
        if not recording:
            raise HTTPException(
                status_code=404,
                detail=f"Audio recording {recording_id} not found"
            )
        
        # Verify file integrity
        integrity_verified = audio_service.verify_audio_integrity(recording_id)
        
        logger.info(
            f"Retrieved metadata for audio recording {recording_id}",
            extra={"recording_id": str(recording_id)}
        )
        
        return AudioMetadataResponse(
            recording_id=recording.recording_id,
            session_id=recording.session_id,
            file_path=recording.file_path,
            duration_seconds=recording.duration_seconds,
            sample_rate=recording.sample_rate,
            channels=recording.channels,
            bit_depth=recording.bit_depth,
            file_size_bytes=recording.file_size_bytes,
            checksum=recording.checksum,
            format=recording.format,
            integrity_verified=integrity_verified,
            uploaded_at=recording.uploaded_at,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get metadata for recording {recording_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve audio metadata: {str(e)}"
        )


@router.delete("/audio/{recording_id}", status_code=204)
async def delete_audio_recording(
    recording_id: uuid.UUID,
    audio_service: AudioService = Depends(get_audio_service),
) -> None:
    """
    Delete an audio recording and its associated file.
    
    Args:
        recording_id: UUID of the audio recording
        audio_service: Audio service dependency
        
    Raises:
        HTTPException: If recording not found or deletion fails
    """
    try:
        success = audio_service.delete_audio_recording(recording_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Audio recording {recording_id} not found"
            )
        
        logger.info(
            f"Deleted audio recording: {recording_id}",
            extra={"recording_id": str(recording_id)}
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning(f"Audio deletion validation failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to delete audio recording {recording_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete audio recording: {str(e)}"
        )