"""
Audio service for business logic and orchestration.
"""

import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..audio.storage import AudioStorageManager
from ..audio.validation import AudioMetadata, AudioValidator, AudioValidationError
from ..core import get_logger
from ..database.models import AudioRecording, RiyazSession
from ..repositories.audio_repository import AudioRepository
from ..repositories.session_repository import SessionRepository

logger = get_logger("services.audio")


class AudioService:
    """
    Service for audio business logic and orchestration.
    
    Coordinates audio processing operations between validation, storage,
    and database layers while enforcing business rules.
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.audio_repository = AudioRepository(db)
        self.session_repository = SessionRepository(db)
        self.storage_manager = AudioStorageManager()
    
    def process_and_store_audio(
        self,
        session_id: UUID,
        audio_file_path: Path,
        original_filename: str
    ) -> AudioRecording:
        """
        Process and store audio file with full validation and metadata extraction.
        
        Args:
            session_id: Session UUID
            audio_file_path: Path to uploaded audio file
            original_filename: Original filename from upload
            
        Returns:
            Created audio recording
            
        Raises:
            ValueError: If session not found or business validation fails
            AudioValidationError: If audio validation fails
        """
        try:
            # Verify session exists
            session = self.session_repository.get_by_session_id(session_id)
            if not session:
                raise ValueError(f"Session {session_id} not found")
            
            # Validate audio file
            try:
                audio_metadata = AudioValidator.validate_audio_file(audio_file_path)
            except AudioValidationError as e:
                logger.error(f"Audio validation failed for {original_filename}: {e}")
                raise
            
            # Business validation
            self._validate_audio_upload(session, audio_metadata)
            
            # Get next take number
            take_number = self.audio_repository.get_next_take_number(session_id)
            
            # Store audio file
            stored_path, actual_take_number = self.storage_manager.store_audio_file(
                audio_file_path,
                session.date,
                session_id,
                take_number
            )
            
            # Create database record
            audio_recording = AudioRecording(
                session_id=session_id,
                take_number=actual_take_number,
                file_path=str(stored_path),
                original_filename=original_filename,
                duration_seconds=audio_metadata.duration_seconds,
                sample_rate=audio_metadata.sample_rate,
                channels=audio_metadata.channels,
                bit_depth=audio_metadata.bit_depth,
                file_size_bytes=audio_metadata.file_size_bytes,
                checksum=audio_metadata.checksum,
                format=audio_metadata.format,
                uploaded_at=datetime.utcnow()
            )
            
            self.db.add(audio_recording)
            self.db.commit()
            self.db.refresh(audio_recording)
            
            logger.info(
                f"Processed and stored audio: {audio_recording.recording_id} "
                f"(session: {session_id}, take: {actual_take_number})",
                extra={
                    "session_id": str(session_id),
                    "recording_id": str(audio_recording.recording_id),
                    "take_number": actual_take_number
                }
            )
            
            return audio_recording
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to process and store audio for session {session_id}: {e}")
            raise
    
    def get_session_audio_recordings(self, session_id: UUID) -> List[AudioRecording]:
        """
        Get all audio recordings for a session.
        
        Args:
            session_id: Session UUID
            
        Returns:
            List of audio recordings for the session
            
        Raises:
            ValueError: If session not found
        """
        try:
            # Verify session exists
            session = self.session_repository.get_by_session_id(session_id)
            if not session:
                raise ValueError(f"Session {session_id} not found")
            
            recordings = self.audio_repository.get_by_session_id(session_id)
            
            logger.info(
                f"Retrieved {len(recordings)} audio recordings for session {session_id}",
                extra={"session_id": str(session_id)}
            )
            
            return recordings
            
        except Exception as e:
            logger.error(f"Failed to get audio recordings for session {session_id}: {e}")
            raise
    
    def get_audio_recording(self, recording_id: UUID) -> Optional[AudioRecording]:
        """
        Get audio recording by ID.
        
        Args:
            recording_id: Recording UUID
            
        Returns:
            Audio recording if found, None otherwise
        """
        try:
            recording = self.audio_repository.get_by_recording_id(recording_id)
            
            if recording:
                logger.info(
                    f"Retrieved audio recording: {recording_id}",
                    extra={"recording_id": str(recording_id)}
                )
            
            return recording
            
        except Exception as e:
            logger.error(f"Failed to get audio recording {recording_id}: {e}")
            raise
    
    def get_audio_file_path(self, recording_id: UUID) -> Optional[Path]:
        """
        Get file path for audio recording.
        
        Args:
            recording_id: Recording UUID
            
        Returns:
            Path to audio file if found and exists, None otherwise
        """
        try:
            recording = self.audio_repository.get_by_recording_id(recording_id)
            if not recording:
                return None
            
            file_path = Path(recording.file_path)
            if not file_path.exists():
                logger.warning(
                    f"Audio file not found on disk: {file_path}",
                    extra={"recording_id": str(recording_id)}
                )
                return None
            
            return file_path
            
        except Exception as e:
            logger.error(f"Failed to get audio file path for recording {recording_id}: {e}")
            raise
    
    def verify_audio_integrity(self, recording_id: UUID) -> bool:
        """
        Verify audio file integrity using stored checksum.
        
        Args:
            recording_id: Recording UUID
            
        Returns:
            True if file integrity is verified, False otherwise
        """
        try:
            recording = self.audio_repository.get_by_recording_id(recording_id)
            if not recording:
                return False
            
            file_path = Path(recording.file_path)
            if not file_path.exists():
                return False
            
            # Validate file and compare checksum
            try:
                current_metadata = AudioValidator.validate_audio_file(file_path)
                integrity_verified = current_metadata.checksum == recording.checksum
                
                if not integrity_verified:
                    logger.warning(
                        f"Audio file integrity check failed: {recording_id}",
                        extra={"recording_id": str(recording_id)}
                    )
                
                return integrity_verified
                
            except AudioValidationError:
                return False
            
        except Exception as e:
            logger.error(f"Failed to verify audio integrity for recording {recording_id}: {e}")
            return False
    
    def delete_audio_recording(self, recording_id: UUID) -> bool:
        """
        Delete audio recording and associated file.
        
        Args:
            recording_id: Recording UUID
            
        Returns:
            True if deleted successfully, False if not found
        """
        try:
            recording = self.audio_repository.get_by_recording_id(recording_id)
            if not recording:
                return False
            
            # Business validation for deletion
            self._validate_audio_deletion(recording)
            
            # Delete file from storage
            file_path = Path(recording.file_path)
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Deleted audio file: {file_path}")
            
            # Delete database record
            success = self.audio_repository.delete(recording)
            
            if success:
                logger.info(
                    f"Deleted audio recording: {recording_id}",
                    extra={"recording_id": str(recording_id)}
                )
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to delete audio recording {recording_id}: {e}")
            raise
    
    def _validate_audio_upload(
        self, 
        session: RiyazSession, 
        audio_metadata: AudioMetadata
    ) -> None:
        """
        Validate audio upload business rules.
        
        Args:
            session: Session for the upload
            audio_metadata: Validated audio metadata
            
        Raises:
            ValueError: If validation fails
        """
        # Business rule: Audio duration should be reasonable (10 seconds to 2 hours)
        if not (10 <= audio_metadata.duration_seconds <= 7200):
            raise ValueError(
                f"Audio duration ({audio_metadata.duration_seconds}s) must be between 10 seconds and 2 hours"
            )
        
        # Business rule: File size should be reasonable (< 500MB)
        max_file_size = 500 * 1024 * 1024  # 500MB
        if audio_metadata.file_size_bytes > max_file_size:
            raise ValueError(
                f"Audio file size ({audio_metadata.file_size_bytes} bytes) exceeds maximum allowed (500MB)"
            )
        
        # Business rule: Limit number of takes per session
        current_take_count = self.audio_repository.count_by_session(session.session_id)
        max_takes_per_session = 50
        if current_take_count >= max_takes_per_session:
            raise ValueError(
                f"Session already has maximum allowed takes ({max_takes_per_session})"
            )
    
    def _validate_audio_deletion(self, recording: AudioRecording) -> None:
        """
        Validate audio deletion business rules.
        
        Args:
            recording: Recording to delete
            
        Raises:
            ValueError: If validation fails
        """
        # Business rule: Cannot delete audio that has been analyzed
        # This would be implemented when analysis relationships are established
        pass