"""
Storage service for managing file system operations and data persistence.

Handles audio files, time-series arrays, and cached data following the
comprehensive data model design for offline-first operation.
"""

import os
import json
import hashlib
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
from uuid import UUID

from ..core import get_logger
from ..core.config import get_settings

logger = get_logger("services.storage")
settings = get_settings()


class StorageService:
    """
    Service for file system storage operations.
    
    Manages the storage strategy defined in the data model design,
    separating database metadata from filesystem content.
    """
    
    def __init__(self):
        self.data_root = Path(settings.DATA_ROOT)
        self._ensure_directory_structure()
    
    def _ensure_directory_structure(self):
        """Ensure all required directories exist."""
        directories = [
            "audio/raw",
            "audio/cleaned", 
            "audio/metadata",
            "cache/pitch_curves",
            "cache/feature_vectors",
            "cache/spectrograms",
            "cache/smoothed_pitch",
            "cache/raga_scores",
            "cache/daily_summaries",
            "calibration/sa_profiles",
            "calibration/mic_profiles",
            "calibration/noise_profiles",
            "spectrograms/raw",
            "spectrograms/cleaned",
            "spectrograms/pitch_overlay",
            "spectrograms/comparison",
            "models/clustering",
            "models/prediction",
            "models/regression",
            "models/voice_signature",
            "backups/full",
            "backups/incremental",
            "backups/exports"
        ]
        
        for directory in directories:
            dir_path = self.data_root / directory
            dir_path.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Ensured directory exists: {dir_path}")
    
    def store_audio_file(
        self, 
        session_id: UUID, 
        recording_id: UUID,
        audio_data: bytes,
        file_format: str = "wav",
        take_number: int = 1
    ) -> Tuple[str, Dict]:
        """
        Store audio file with proper naming and metadata.
        
        Args:
            session_id: Session UUID
            recording_id: Recording UUID
            audio_data: Raw audio data
            file_format: Audio file format
            take_number: Take number for the recording
            
        Returns:
            Tuple of (file_path, metadata_dict)
        """
        try:
            # Create date-based directory structure
            from datetime import datetime
            now = datetime.now()
            date_path = f"{now.year:04d}/{now.month:02d}/{now.day:02d}"
            
            # Ensure directory exists
            audio_dir = self.data_root / "audio" / "raw" / date_path
            audio_dir.mkdir(parents=True, exist_ok=True)
            
            # Generate filename
            filename = f"{session_id}_{recording_id}_{take_number:02d}.{file_format}"
            file_path = audio_dir / filename
            
            # Write audio data
            with open(file_path, 'wb') as f:
                f.write(audio_data)
            
            # Compute file metadata
            file_size = len(audio_data)
            checksum = hashlib.sha256(audio_data).hexdigest()
            
            # Relative path for database storage
            relative_path = str(file_path.relative_to(self.data_root))
            
            metadata = {
                'file_size_bytes': file_size,
                'checksum': checksum,
                'file_format': file_format
            }
            
            logger.info(f"Stored audio file: {relative_path}")
            return relative_path, metadata
            
        except Exception as e:
            logger.error(f"Failed to store audio file for recording {recording_id}: {e}")
            raise
    
    def store_pitch_contour(
        self, 
        recording_id: UUID,
        timestamps: np.ndarray,
        frequencies: np.ndarray,
        confidences: np.ndarray,
        algorithm: str
    ) -> Dict[str, bytes]:
        """
        Store pitch contour time-series data as compressed arrays.
        
        Args:
            recording_id: Recording UUID
            timestamps: Time stamps array
            frequencies: Frequency values array
            confidences: Confidence scores array
            algorithm: Extraction algorithm name
            
        Returns:
            Dictionary with compressed binary data
        """
        try:
            # Compress arrays using numpy's built-in compression
            import io
            
            def compress_array(arr: np.ndarray) -> bytes:
                buffer = io.BytesIO()
                np.savez_compressed(buffer, data=arr)
                return buffer.getvalue()
            
            compressed_data = {
                'timestamps': compress_array(timestamps),
                'frequencies': compress_array(frequencies),
                'confidences': compress_array(confidences)
            }
            
            # Also save to cache directory for quick access
            cache_dir = self.data_root / "cache" / "pitch_curves"
            cache_file = cache_dir / f"{recording_id}_{algorithm}.npz"
            
            np.savez_compressed(
                cache_file,
                timestamps=timestamps,
                frequencies=frequencies,
                confidences=confidences
            )
            
            logger.info(f"Stored pitch contour for recording {recording_id}")
            return compressed_data
            
        except Exception as e:
            logger.error(f"Failed to store pitch contour for recording {recording_id}: {e}")
            raise
    
    def load_pitch_contour(
        self, 
        recording_id: UUID, 
        algorithm: str
    ) -> Optional[Dict[str, np.ndarray]]:
        """
        Load pitch contour from cache.
        
        Args:
            recording_id: Recording UUID
            algorithm: Extraction algorithm name
            
        Returns:
            Dictionary with arrays or None if not found
        """
        try:
            cache_file = self.data_root / "cache" / "pitch_curves" / f"{recording_id}_{algorithm}.npz"
            
            if not cache_file.exists():
                return None
            
            data = np.load(cache_file)
            return {
                'timestamps': data['timestamps'],
                'frequencies': data['frequencies'],
                'confidences': data['confidences']
            }
            
        except Exception as e:
            logger.error(f"Failed to load pitch contour for recording {recording_id}: {e}")
            return None
    
    def decompress_array_data(self, compressed_data: bytes) -> np.ndarray:
        """
        Decompress array data stored in database.
        
        Args:
            compressed_data: Compressed binary data
            
        Returns:
            Decompressed numpy array
        """
        try:
            import io
            buffer = io.BytesIO(compressed_data)
            data = np.load(buffer)
            return data['data']
            
        except Exception as e:
            logger.error(f"Failed to decompress array data: {e}")
            raise
    
    def store_spectral_features(
        self, 
        recording_id: UUID,
        features: Dict[str, np.ndarray]
    ) -> Dict[str, bytes]:
        """
        Store spectral features as compressed arrays.
        
        Args:
            recording_id: Recording UUID
            features: Dictionary of feature arrays
            
        Returns:
            Dictionary with compressed binary data
        """
        try:
            import io
            
            def compress_array(arr: np.ndarray) -> bytes:
                buffer = io.BytesIO()
                np.savez_compressed(buffer, data=arr)
                return buffer.getvalue()
            
            compressed_features = {}
            
            # Compress each feature array
            for feature_name, feature_data in features.items():
                if isinstance(feature_data, np.ndarray):
                    compressed_features[feature_name] = compress_array(feature_data)
            
            # Also save to cache directory
            cache_dir = self.data_root / "cache" / "feature_vectors"
            cache_file = cache_dir / f"{recording_id}_spectral.npz"
            
            np.savez_compressed(cache_file, **features)
            
            logger.info(f"Stored spectral features for recording {recording_id}")
            return compressed_features
            
        except Exception as e:
            logger.error(f"Failed to store spectral features for recording {recording_id}: {e}")
            raise
    
    def store_daily_summary_cache(self, date_str: str, summary_data: Dict) -> str:
        """
        Store daily summary in cache for quick access.
        
        Args:
            date_str: Date string (YYYY-MM-DD)
            summary_data: Summary data dictionary
            
        Returns:
            Cache file path
        """
        try:
            cache_dir = self.data_root / "cache" / "daily_summaries"
            cache_file = cache_dir / f"{date_str}.json"
            
            with open(cache_file, 'w') as f:
                json.dump(summary_data, f, indent=2, default=str)
            
            logger.info(f"Stored daily summary cache for {date_str}")
            return str(cache_file)
            
        except Exception as e:
            logger.error(f"Failed to store daily summary cache for {date_str}: {e}")
            raise
    
    def load_daily_summary_cache(self, date_str: str) -> Optional[Dict]:
        """
        Load daily summary from cache.
        
        Args:
            date_str: Date string (YYYY-MM-DD)
            
        Returns:
            Summary data or None if not found
        """
        try:
            cache_file = self.data_root / "cache" / "daily_summaries" / f"{date_str}.json"
            
            if not cache_file.exists():
                return None
            
            with open(cache_file, 'r') as f:
                return json.load(f)
                
        except Exception as e:
            logger.error(f"Failed to load daily summary cache for {date_str}: {e}")
            return None
    
    def get_audio_file_path(self, relative_path: str) -> Path:
        """
        Get absolute path for audio file.
        
        Args:
            relative_path: Relative path from data root
            
        Returns:
            Absolute path to audio file
        """
        return self.data_root / relative_path
    
    def verify_audio_file_integrity(self, relative_path: str, expected_checksum: str) -> bool:
        """
        Verify audio file integrity using checksum.
        
        Args:
            relative_path: Relative path from data root
            expected_checksum: Expected SHA256 checksum
            
        Returns:
            True if file is intact, False otherwise
        """
        try:
            file_path = self.data_root / relative_path
            
            if not file_path.exists():
                logger.warning(f"Audio file not found: {file_path}")
                return False
            
            # Compute current checksum
            with open(file_path, 'rb') as f:
                file_data = f.read()
                current_checksum = hashlib.sha256(file_data).hexdigest()
            
            if current_checksum != expected_checksum:
                logger.error(f"Checksum mismatch for {file_path}: expected {expected_checksum}, got {current_checksum}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to verify file integrity for {relative_path}: {e}")
            return False
    
    def cleanup_cache(self, older_than_days: int = 30):
        """
        Clean up old cache files.
        
        Args:
            older_than_days: Remove files older than this many days
        """
        try:
            from datetime import datetime, timedelta
            cutoff_time = datetime.now() - timedelta(days=older_than_days)
            
            cache_dirs = [
                "cache/pitch_curves",
                "cache/feature_vectors", 
                "cache/spectrograms",
                "cache/daily_summaries"
            ]
            
            total_removed = 0
            
            for cache_dir in cache_dirs:
                dir_path = self.data_root / cache_dir
                if not dir_path.exists():
                    continue
                
                for file_path in dir_path.iterdir():
                    if file_path.is_file():
                        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                        if file_time < cutoff_time:
                            file_path.unlink()
                            total_removed += 1
            
            logger.info(f"Cleaned up {total_removed} cache files older than {older_than_days} days")
            
        except Exception as e:
            logger.error(f"Failed to cleanup cache: {e}")
            raise
    
    def get_storage_stats(self) -> Dict:
        """
        Get storage usage statistics.
        
        Returns:
            Dictionary with storage statistics
        """
        try:
            def get_dir_size(path: Path) -> int:
                """Get total size of directory."""
                total = 0
                if path.exists() and path.is_dir():
                    for file_path in path.rglob('*'):
                        if file_path.is_file():
                            total += file_path.stat().st_size
                return total
            
            stats = {
                'total_size_bytes': get_dir_size(self.data_root),
                'audio_size_bytes': get_dir_size(self.data_root / "audio"),
                'cache_size_bytes': get_dir_size(self.data_root / "cache"),
                'spectrograms_size_bytes': get_dir_size(self.data_root / "spectrograms"),
                'models_size_bytes': get_dir_size(self.data_root / "models"),
                'backups_size_bytes': get_dir_size(self.data_root / "backups")
            }
            
            # Convert to human readable
            for key in stats:
                size_mb = stats[key] / (1024 * 1024)
                stats[f"{key.replace('_bytes', '_mb')}"] = round(size_mb, 2)
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get storage stats: {e}")
            raise