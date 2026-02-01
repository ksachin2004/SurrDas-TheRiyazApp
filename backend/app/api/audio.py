"""
API endpoints for audio recording management.

Handles audio file upload, storage, and metadata retrieval for riyaz sessions.
"""

import tempfile
import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..audio import AudioStorageManager, AudioValidator
from ..audio.validation import AudioValidationError
from ..core import get_logger
from ..database import AudioRecording, RecordingSource, RiyazSession, get_database_session
from .schemas import (
    AudioListResponse,
    AudioMetadataResponse,
    AudioRecordingResponse,
    AudioUploadResponse,
)

logger = get_logger("api.audio")
router = APIRouter(prefix="/sessions", tags=["audio"])

# Initialize audio components
storage_manager = AudioStorageManager()


@router.post("/{session_id}/audio", response_model=AudioUploadResponse, status_code=201)
async def upload_audio(
    session_id: str,
    audio_file: UploadFile = File(...),
    db: Session = Depends(get_database_session),
) -> AudioUploadResponse:
    """
    Upload and store audio file for a riyaz session.
    
    Args:
        session_id: UUID of the riyaz session
        audio_file: WAV audio file upload
        db: Database session
        
    Returns:
        Audio upload confirmation with metadata
        
    Raises:
        HTTPException: If upload fails or validation errors occur
    """
    try:
        # Verify session exists
        session = db.query(RiyazSession).filter(
            RiyazSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        # Validate file type
        if not audio_file.filename or not audio_file.filename.lower().endswith('.wav'):
            raise HTTPException(
                status_code=400,
                detail="Only WAV files are supported. Please upload a .wav file."
            )
        
        # Create temporary file for validation
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            
            try:
                # Write uploaded content to temporary file
                content = await audio_file.read()
                temp_file.write(content)
                temp_file.flush()
                
                # Validate audio file
                try:
                    audio_metadata = AudioValidator.validate_audio_file(temp_path)
                except AudioValidationError as e:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Audio validation failed: {str(e)}"
                    )
                
                # Get next take number
                take_number = storage_manager.get_next_take_number(
                    session_id, session.date
                )
                
                # Store audio file
                stored_path, actual_take_number = storage_manager.store_audio_file(
                    temp_path, session_id, take_number, session.date
                )
                
                # Create database record
                audio_recording = AudioRecording(
                    session_id=session_id,
                    file_path=str(stored_path.relative_to(storage_manager.base_path)),
                    duration_seconds=audio_metadata.duration_seconds,
                    sample_rate=audio_metadata.sample_rate,
                    channels=audio_metadata.channels,
                    bit_depth=audio_metadata.bit_depth,
                    recording_source=RecordingSource.IMPORT,
                    raga_context=session.raga,
                    take_number=actual_take_number,
                    file_size_bytes=audio_metadata.file_size_bytes,
                    checksum=audio_metadata.checksum,
                )
                
                db.add(audio_recording)
                db.commit()
                db.refresh(audio_recording)
                
                logger.info(
                    f"Audio uploaded successfully: {audio_recording.recording_id} "
                    f"(session: {session_id}, take: {actual_take_number})",
                    extra={"session_id": session_id, "recording_id": str(audio_recording.recording_id)}
                )
                
                return AudioUploadResponse(
                    recording_id=uuid.UUID(audio_recording.recording_id),
                    session_id=session_id,
                    take_number=actual_take_number,
                    duration_seconds=audio_metadata.duration_seconds,
                    file_size_bytes=audio_metadata.file_size_bytes,
                    message=f"Audio uploaded successfully as take {actual_take_number}",
                )
                
            finally:
                # Clean up temporary file
                temp_path.unlink(missing_ok=True)
                
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Audio upload failed for session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Audio upload failed: {str(e)}"
        )


@router.get("/{session_id}/audio", response_model=AudioListResponse)
async def list_session_audio(
    session_id: str,
    db: Session = Depends(get_database_session),
) -> AudioListResponse:
    """
    List all audio recordings for a riyaz session.
    
    Args:
        session_id: UUID of the riyaz session
        db: Database session
        
    Returns:
        List of audio recordings with metadata
        
    Raises:
        HTTPException: If session not found
    """
    try:
        # Verify session exists
        session = db.query(RiyazSession).filter(
            RiyazSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(
                status_code=404,
                detail=f"Session {session_id} not found"
            )
        
        # Get audio recordings for session
        recordings = db.query(AudioRecording).filter(
            AudioRecording.session_id == session_id
        ).order_by(AudioRecording.take_number).all()
        
        logger.info(
            f"Retrieved {len(recordings)} audio recordings for session {session_id}",
            extra={"session_id": session_id}
        )
        
        return AudioListResponse(
            recordings=[AudioRecordingResponse.from_orm(recording) for recording in recordings],
            total_count=len(recordings),
            session_id=session_id,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to list audio for session {session_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve audio recordings: {str(e)}"
        )


@router.get("/audio/{recording_id}/metadata", response_model=AudioMetadataResponse)
async def get_audio_metadata(
    recording_id: str,
    db: Session = Depends(get_database_session),
) -> AudioMetadataResponse:
    """
    Get detailed metadata for an audio recording.
    
    Args:
        recording_id: UUID of the audio recording
        db: Database session
        
    Returns:
        Detailed audio metadata including file verification
        
    Raises:
        HTTPException: If recording not found
    """
    try:
        # Get audio recording
        recording = db.query(AudioRecording).filter(
            AudioRecording.recording_id == recording_id
        ).first()
        
        if not recording:
            raise HTTPException(
                status_code=404,
                detail=f"Audio recording {recording_id} not found"
            )
        
        # Check if file exists
        file_path = storage_manager.base_path / recording.file_path
        file_exists = file_path.exists()
        
        # Verify file integrity if file exists
        integrity_verified = None
        if file_exists and recording.checksum:
            integrity_verified = storage_manager.verify_file_integrity(
                file_path, recording.checksum
            )
        
        # Generate audio summary
        audio_summary = AudioValidator.get_audio_info_summary(
            type('AudioMetadata', (), {
                'format': 'WAV',
                'duration_seconds': recording.duration_seconds,
                'sample_rate': recording.sample_rate,
                'channels': recording.channels,
                'bit_depth': recording.bit_depth,
                'file_size_bytes': recording.file_size_bytes,
            })()
        )
        
        logger.info(
            f"Retrieved metadata for audio recording {recording_id}",
            extra={"recording_id": recording_id}
        )
        
        return AudioMetadataResponse(
            recording_id=uuid.UUID(recording.recording_id),
            session_id=recording.session_id,
            file_path=recording.file_path,
            duration_seconds=recording.duration_seconds,
            sample_rate=recording.sample_rate,
            channels=recording.channels,
            bit_depth=recording.bit_depth,
            recording_source=recording.recording_source,
            raga_context=recording.raga_context,
            take_number=recording.take_number,
            file_size_bytes=recording.file_size_bytes,
            checksum=recording.checksum,
            created_at=recording.created_at,
            format_info="WAV (PCM)",
            audio_summary=audio_summary,
            file_exists=file_exists,
            integrity_verified=integrity_verified,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get metadata for recording {recording_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve audio metadata: {str(e)}"
        )