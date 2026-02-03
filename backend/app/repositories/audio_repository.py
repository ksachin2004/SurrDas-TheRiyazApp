"""
Audio repository for data access operations.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..core import get_logger
from ..database.models import AudioRecording
from .base_repository import BaseRepository

logger = get_logger("repositories.audio")


class AudioRepository(BaseRepository[AudioRecording, dict, dict]):
    """
    Repository for audio recording data access operations.
    
    Provides specialized queries for audio management while maintaining
    strict separation from business logic.
    """
    
    def __init__(self, db: Session):
        super().__init__(AudioRecording, db)
    
    def get_by_recording_id(self, recording_id: UUID) -> Optional[AudioRecording]:
        """
        Get audio recording by recording_id UUID.
        
        Args:
            recording_id: Recording UUID
            
        Returns:
            Audio recording if found, None otherwise
        """
        try:
            return self.db.query(AudioRecording).filter(
                AudioRecording.recording_id == recording_id
            ).first()
        except Exception as e:
            logger.error(f"Failed to get audio recording by recording_id {recording_id}: {e}")
            raise
    
    def get_by_session_id(self, session_id: UUID) -> List[AudioRecording]:
        """
        Get all audio recordings for a session.
        
        Args:
            session_id: Session UUID
            
        Returns:
            List of audio recordings for the session
        """
        try:
            return self.db.query(AudioRecording).filter(
                AudioRecording.session_id == session_id
            ).order_by(AudioRecording.take_number).all()
        except Exception as e:
            logger.error(f"Failed to get audio recordings for session {session_id}: {e}")
            raise
    
    def get_by_file_path(self, file_path: str) -> Optional[AudioRecording]:
        """
        Get audio recording by file path.
        
        Args:
            file_path: Audio file path
            
        Returns:
            Audio recording if found, None otherwise
        """
        try:
            return self.db.query(AudioRecording).filter(
                AudioRecording.file_path == file_path
            ).first()
        except Exception as e:
            logger.error(f"Failed to get audio recording by file path {file_path}: {e}")
            raise
    
    def get_next_take_number(self, session_id: UUID) -> int:
        """
        Get the next take number for a session.
        
        Args:
            session_id: Session UUID
            
        Returns:
            Next take number (1-based)
        """
        try:
            max_take = self.db.query(
                AudioRecording.take_number
            ).filter(
                AudioRecording.session_id == session_id
            ).order_by(AudioRecording.take_number.desc()).first()
            
            return (max_take[0] + 1) if max_take else 1
        except Exception as e:
            logger.error(f"Failed to get next take number for session {session_id}: {e}")
            raise
    
    def count_by_session(self, session_id: UUID) -> int:
        """
        Count audio recordings for a session.
        
        Args:
            session_id: Session UUID
            
        Returns:
            Number of audio recordings for the session
        """
        try:
            return self.db.query(AudioRecording).filter(
                AudioRecording.session_id == session_id
            ).count()
        except Exception as e:
            logger.error(f"Failed to count audio recordings for session {session_id}: {e}")
            raise