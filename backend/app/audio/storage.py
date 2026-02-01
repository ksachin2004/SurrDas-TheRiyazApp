"""
Audio storage management for Riyaz Tracker.

Handles deterministic file storage with immutable audio preservation.
"""

import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

from ..core import get_logger, settings

logger = get_logger("audio.storage")


class AudioStorageError(Exception):
    """Raised when audio storage operations fail."""
    pass


class AudioStorageManager:
    """
    Manages audio file storage with deterministic paths and immutable preservation.
    
    Storage structure:
    data/audio/YYYY/MM/session_id/take_01.wav
                                  take_02.wav
                                  ...
    """
    
    def __init__(self, base_path: Optional[Path] = None):
        """
        Initialize storage manager.
        
        Args:
            base_path: Base directory for audio storage (defaults to settings.audio_root)
        """
        self.base_path = base_path or settings.audio_root
        self.raw_audio_path = self.base_path / "raw"
        
        # Ensure base directories exist
        self._ensure_directories()
    
    def _ensure_directories(self) -> None:
        """Create required directory structure."""
        try:
            self.base_path.mkdir(parents=True, exist_ok=True)
            self.raw_audio_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Audio storage initialized: {self.base_path}")
        except Exception as e:
            raise AudioStorageError(f"Failed to create audio directories: {e}")
    
    def generate_storage_path(
        self, 
        session_id: str, 
        take_number: int,
        session_date: Optional[datetime] = None
    ) -> Path:
        """
        Generate deterministic storage path for audio file.
        
        Args:
            session_id: Riyaz session identifier
            take_number: Take number for this session
            session_date: Session date (defaults to current date)
            
        Returns:
            Path where audio file should be stored
        """
        if session_date is None:
            session_date = datetime.now()
        
        # Create year/month directory structure
        year_month_dir = self.raw_audio_path / f"{session_date.year:04d}" / f"{session_date.month:02d}"
        
        # Session-specific directory
        session_dir = year_month_dir / session_id
        
        # Generate filename with zero-padded take number
        filename = f"take_{take_number:02d}.wav"
        
        return session_dir / filename
    
    def get_next_take_number(self, session_id: str, session_date: Optional[datetime] = None) -> int:
        """
        Get the next available take number for a session.
        
        Args:
            session_id: Riyaz session identifier
            session_date: Session date (defaults to current date)
            
        Returns:
            Next available take number (starting from 1)
        """
        if session_date is None:
            session_date = datetime.now()
        
        # Get session directory
        year_month_dir = self.raw_audio_path / f"{session_date.year:04d}" / f"{session_date.month:02d}"
        session_dir = year_month_dir / session_id
        
        if not session_dir.exists():
            return 1
        
        # Find existing take files
        existing_takes = list(session_dir.glob("take_*.wav"))
        
        if not existing_takes:
            return 1
        
        # Extract take numbers and find the maximum
        take_numbers = []
        for take_file in existing_takes:
            try:
                # Extract number from "take_XX.wav"
                take_num_str = take_file.stem.split("_")[1]
                take_numbers.append(int(take_num_str))
            except (IndexError, ValueError):
                logger.warning(f"Invalid take filename format: {take_file.name}")
                continue
        
        return max(take_numbers) + 1 if take_numbers else 1
    
    def store_audio_file(
        self, 
        source_path: Path, 
        session_id: str,
        take_number: Optional[int] = None,
        session_date: Optional[datetime] = None
    ) -> Tuple[Path, int]:
        """
        Store audio file in the managed storage system.
        
        Args:
            source_path: Path to source audio file
            session_id: Riyaz session identifier
            take_number: Specific take number (auto-generated if None)
            session_date: Session date (defaults to current date)
            
        Returns:
            Tuple of (stored_file_path, take_number)
            
        Raises:
            AudioStorageError: If storage operation fails
        """
        if not source_path.exists():
            raise AudioStorageError(f"Source audio file does not exist: {source_path}")
        
        # Determine take number
        if take_number is None:
            take_number = self.get_next_take_number(session_id, session_date)
        
        # Generate target path
        target_path = self.generate_storage_path(session_id, take_number, session_date)
        
        # Check if target already exists
        if target_path.exists():
            raise AudioStorageError(
                f"Audio file already exists: {target_path}. "
                f"Audio files are immutable and cannot be overwritten."
            )
        
        try:
            # Create directory structure
            target_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Copy file (preserving original)
            shutil.copy2(source_path, target_path)
            
            # Verify copy was successful
            if not target_path.exists():
                raise AudioStorageError("File copy verification failed")
            
            # Verify file size matches
            source_size = source_path.stat().st_size
            target_size = target_path.stat().st_size
            
            if source_size != target_size:
                # Clean up partial copy
                target_path.unlink(missing_ok=True)
                raise AudioStorageError(
                    f"File copy size mismatch: {source_size} != {target_size}"
                )
            
            logger.info(
                f"Audio file stored successfully: {target_path} "
                f"(session: {session_id}, take: {take_number})"
            )
            
            return target_path, take_number
            
        except Exception as e:
            # Clean up partial copy on failure
            if target_path.exists():
                target_path.unlink(missing_ok=True)
            
            raise AudioStorageError(f"Failed to store audio file: {e}")
    
    def get_session_audio_files(self, session_id: str, session_date: Optional[datetime] = None) -> list[Path]:
        """
        Get all audio files for a session.
        
        Args:
            session_id: Riyaz session identifier
            session_date: Session date (defaults to current date)
            
        Returns:
            List of audio file paths for the session
        """
        if session_date is None:
            session_date = datetime.now()
        
        # Get session directory
        year_month_dir = self.raw_audio_path / f"{session_date.year:04d}" / f"{session_date.month:02d}"
        session_dir = year_month_dir / session_id
        
        if not session_dir.exists():
            return []
        
        # Find all take files, sorted by take number
        take_files = sorted(session_dir.glob("take_*.wav"))
        return take_files
    
    def verify_file_integrity(self, file_path: Path, expected_checksum: str) -> bool:
        """
        Verify file integrity using checksum.
        
        Args:
            file_path: Path to audio file
            expected_checksum: Expected SHA-256 checksum
            
        Returns:
            True if file integrity is verified
        """
        if not file_path.exists():
            return False
        
        try:
            from .validation import AudioValidator
            actual_checksum = AudioValidator._calculate_file_checksum(file_path)
            return actual_checksum == expected_checksum
        except Exception as e:
            logger.error(f"File integrity check failed: {e}")
            return False
    
    def get_storage_stats(self) -> dict:
        """
        Get storage statistics.
        
        Returns:
            Dictionary with storage information
        """
        try:
            total_files = 0
            total_size = 0
            
            if self.raw_audio_path.exists():
                for audio_file in self.raw_audio_path.rglob("*.wav"):
                    total_files += 1
                    total_size += audio_file.stat().st_size
            
            return {
                "total_files": total_files,
                "total_size_bytes": total_size,
                "total_size_mb": total_size / (1024 * 1024),
                "storage_path": str(self.raw_audio_path),
            }
        except Exception as e:
            logger.error(f"Failed to get storage stats: {e}")
            return {
                "total_files": 0,
                "total_size_bytes": 0,
                "total_size_mb": 0.0,
                "storage_path": str(self.raw_audio_path),
                "error": str(e),
            }