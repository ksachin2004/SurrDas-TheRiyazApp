"""
Audio validation utilities for Riyaz Tracker.

Validates audio format, quality, and integrity for musical analysis.
"""

import hashlib
import wave
from pathlib import Path
from typing import Dict, Optional, Tuple

import soundfile as sf
from pydantic import BaseModel

from ..core import get_logger

logger = get_logger("audio.validation")


class AudioMetadata(BaseModel):
    """Audio file metadata extracted during validation."""
    
    duration_seconds: float
    sample_rate: int
    channels: int
    bit_depth: int
    file_size_bytes: int
    checksum: str
    format: str


class AudioValidationError(Exception):
    """Raised when audio validation fails."""
    pass


class AudioValidator:
    """
    Validates audio files for musical analysis requirements.
    
    Ensures audio meets the strict requirements for Riyaz analysis:
    - WAV format (PCM)
    - 44100 Hz sample rate
    - Mono channel
    - 16-bit depth
    """
    
    # Required audio specifications
    REQUIRED_SAMPLE_RATE = 44100
    REQUIRED_CHANNELS = 1
    REQUIRED_BIT_DEPTH = 16
    REQUIRED_FORMAT = "WAV"
    
    # Quality thresholds
    MIN_DURATION_SECONDS = 5.0
    MAX_DURATION_SECONDS = 7200.0  # 2 hours
    MAX_FILE_SIZE_MB = 500
    
    @classmethod
    def validate_audio_file(cls, file_path: Path) -> AudioMetadata:
        """
        Validate an audio file and extract metadata.
        
        Args:
            file_path: Path to the audio file
            
        Returns:
            AudioMetadata with validated information
            
        Raises:
            AudioValidationError: If validation fails
        """
        if not file_path.exists():
            raise AudioValidationError(f"Audio file does not exist: {file_path}")
        
        try:
            # Get file size
            file_size = file_path.stat().st_size
            
            # Check file size limit
            if file_size > cls.MAX_FILE_SIZE_MB * 1024 * 1024:
                raise AudioValidationError(
                    f"File too large: {file_size / (1024*1024):.1f}MB "
                    f"(max: {cls.MAX_FILE_SIZE_MB}MB)"
                )
            
            # Read audio file with soundfile
            with sf.SoundFile(str(file_path)) as audio_file:
                sample_rate = audio_file.samplerate
                channels = audio_file.channels
                frames = len(audio_file)
                duration = frames / sample_rate
                
                # Get format information
                format_info = audio_file.format
                subtype_info = audio_file.subtype
                
            # Validate format
            if not format_info.upper().startswith("WAV"):
                raise AudioValidationError(
                    f"Invalid format: {format_info}. Only WAV files are supported."
                )
            
            # Validate sample rate
            if sample_rate != cls.REQUIRED_SAMPLE_RATE:
                raise AudioValidationError(
                    f"Invalid sample rate: {sample_rate}Hz. "
                    f"Required: {cls.REQUIRED_SAMPLE_RATE}Hz"
                )
            
            # Validate channels
            if channels != cls.REQUIRED_CHANNELS:
                raise AudioValidationError(
                    f"Invalid channel count: {channels}. "
                    f"Required: {cls.REQUIRED_CHANNELS} (mono)"
                )
            
            # Determine bit depth from subtype
            bit_depth = cls._get_bit_depth_from_subtype(subtype_info)
            if bit_depth != cls.REQUIRED_BIT_DEPTH:
                raise AudioValidationError(
                    f"Invalid bit depth: {bit_depth}-bit. "
                    f"Required: {cls.REQUIRED_BIT_DEPTH}-bit"
                )
            
            # Validate duration
            if duration < cls.MIN_DURATION_SECONDS:
                raise AudioValidationError(
                    f"Recording too short: {duration:.1f}s "
                    f"(minimum: {cls.MIN_DURATION_SECONDS}s)"
                )
            
            if duration > cls.MAX_DURATION_SECONDS:
                raise AudioValidationError(
                    f"Recording too long: {duration:.1f}s "
                    f"(maximum: {cls.MAX_DURATION_SECONDS}s)"
                )
            
            # Calculate checksum
            checksum = cls._calculate_file_checksum(file_path)
            
            logger.info(
                f"Audio validation successful: {duration:.1f}s, "
                f"{sample_rate}Hz, {channels}ch, {bit_depth}-bit"
            )
            
            return AudioMetadata(
                duration_seconds=duration,
                sample_rate=sample_rate,
                channels=channels,
                bit_depth=bit_depth,
                file_size_bytes=file_size,
                checksum=checksum,
                format=format_info,
            )
            
        except sf.LibsndfileError as e:
            raise AudioValidationError(f"Invalid audio file: {e}")
        except Exception as e:
            logger.error(f"Audio validation failed: {e}")
            raise AudioValidationError(f"Audio validation failed: {e}")
    
    @classmethod
    def validate_wav_header(cls, file_path: Path) -> Dict[str, any]:
        """
        Validate WAV file header using wave module for additional verification.
        
        Args:
            file_path: Path to WAV file
            
        Returns:
            Dictionary with WAV header information
            
        Raises:
            AudioValidationError: If WAV header is invalid
        """
        try:
            with wave.open(str(file_path), 'rb') as wav_file:
                return {
                    'channels': wav_file.getnchannels(),
                    'sample_width': wav_file.getsampwidth(),
                    'sample_rate': wav_file.getframerate(),
                    'frames': wav_file.getnframes(),
                    'compression': wav_file.getcomptype(),
                    'compression_name': wav_file.getcompname(),
                }
        except wave.Error as e:
            raise AudioValidationError(f"Invalid WAV header: {e}")
    
    @staticmethod
    def _get_bit_depth_from_subtype(subtype: str) -> int:
        """Extract bit depth from soundfile subtype."""
        subtype_map = {
            'PCM_16': 16,
            'PCM_24': 24,
            'PCM_32': 32,
            'FLOAT': 32,
            'DOUBLE': 64,
        }
        return subtype_map.get(subtype, 16)  # Default to 16-bit
    
    @staticmethod
    def _calculate_file_checksum(file_path: Path) -> str:
        """Calculate SHA-256 checksum of file for integrity verification."""
        sha256_hash = hashlib.sha256()
        
        with open(file_path, "rb") as f:
            # Read file in chunks to handle large files
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        
        return sha256_hash.hexdigest()
    
    @classmethod
    def get_audio_info_summary(cls, metadata: AudioMetadata) -> str:
        """Generate human-readable summary of audio information."""
        return (
            f"{metadata.format} • {metadata.duration_seconds:.1f}s • "
            f"{metadata.sample_rate}Hz • {metadata.channels}ch • "
            f"{metadata.bit_depth}-bit • {metadata.file_size_bytes / 1024:.1f}KB"
        )