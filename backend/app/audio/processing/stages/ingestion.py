"""
Audio Ingestion & Validation Stage

First stage of the audio processing pipeline. Handles loading audio files,
format validation, and initial quality assessment.
"""

import numpy as np
import soundfile as sf
import librosa
from pathlib import Path
from typing import Dict, Any, Tuple
import hashlib
import logging

from ..exceptions import AudioIngestionError, UnsupportedFormatError, CorruptedAudioError

logger = logging.getLogger(__name__)


class AudioIngestionStage:
    """
    Audio ingestion and validation stage.
    
    Responsibilities:
    - Load audio files in various formats
    - Validate file integrity and format support
    - Perform initial quality assessment
    - Resample to target sample rate
    - Convert to mono if necessary
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.target_sample_rate = config['target_sample_rate']
        self.supported_formats = {'.wav', '.flac', '.m4a', '.mp3', '.aiff', '.au'}
        
        # Quality thresholds
        self.min_duration = config.get('min_duration_seconds', 5.0)
        self.max_duration = config.get('max_duration_seconds', 7200.0)  # 2 hours
        self.min_sample_rate = config.get('min_sample_rate', 8000)
        self.min_bit_depth = config.get('min_bit_depth', 16)
        self.max_clipping_percent = config.get('max_clipping_percent', 5.0)
        self.min_dynamic_range_db = config.get('min_dynamic_range_db', 20.0)
        
    def process(self, audio_file_path: Path, context: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Process audio file ingestion and validation.
        
        Args:
            audio_file_path: Path to the audio file
            context: Processing context
            
        Returns:
            Tuple of (audio_data, validation_results)
            
        Raises:
            AudioIngestionError: If ingestion fails
        """
        logger.info(f"Ingesting audio file: {audio_file_path}")
        
        try:
            # Validate file exists and format
            self._validate_file_path(audio_file_path)
            
            # Load audio file
            audio_data = self._load_audio_file(audio_file_path)
            
            # Perform validation checks
            validation_results = self._validate_audio_quality(audio_data, audio_file_path)
            
            # Log results
            self._log_ingestion_results(audio_data, validation_results)
            
            return audio_data, validation_results
            
        except Exception as e:
            logger.error(f"Audio ingestion failed: {e}")
            raise AudioIngestionError(f"Failed to ingest audio file: {e}") from e
    
    def _validate_file_path(self, file_path: Path) -> None:
        """Validate file exists and has supported format."""
        if not file_path.exists():
            raise AudioIngestionError(f"Audio file not found: {file_path}")
        
        if not file_path.is_file():
            raise AudioIngestionError(f"Path is not a file: {file_path}")
        
        if file_path.suffix.lower() not in self.supported_formats:
            raise UnsupportedFormatError(
                f"Unsupported audio format: {file_path.suffix}. "
                f"Supported formats: {', '.join(self.supported_formats)}"
            )
    
    def _load_audio_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Load audio file and prepare for processing.
        
        Returns:
            Dictionary containing audio data and metadata
        """
        try:
            # Get file info first
            info = sf.info(str(file_path))
            
            # Load audio data
            samples, original_sr = librosa.load(
                str(file_path),
                sr=None,  # Keep original sample rate initially
                mono=False  # Keep original channels initially
            )
            
            # Handle channel conversion
            if samples.ndim > 1:
                # Convert stereo to mono using RMS combination
                samples = np.sqrt(np.mean(samples**2, axis=0))
                logger.debug("Converted stereo to mono using RMS combination")
            
            # Resample if necessary
            if original_sr != self.target_sample_rate:
                samples = librosa.resample(
                    samples,
                    orig_sr=original_sr,
                    target_sr=self.target_sample_rate
                )
                logger.debug(f"Resampled from {original_sr} Hz to {self.target_sample_rate} Hz")
            
            # Calculate file checksum for integrity verification
            file_checksum = self._calculate_file_checksum(file_path)
            
            # Prepare audio data structure
            audio_data = {
                'samples': samples,
                'sample_rate': self.target_sample_rate,
                'original_sample_rate': original_sr,
                'original_channels': info.channels,
                'original_duration': info.duration,
                'duration': len(samples) / self.target_sample_rate,
                'file_path': str(file_path),
                'file_size_bytes': file_path.stat().st_size,
                'file_checksum': file_checksum,
                'format': info.format,
                'subtype': info.subtype,
                'bit_depth': self._estimate_bit_depth(info)
            }
            
            return audio_data
            
        except Exception as e:
            logger.error(f"Failed to load audio file {file_path}: {e}")
            raise CorruptedAudioError(f"Cannot load audio file: {e}") from e
    
    def _calculate_file_checksum(self, file_path: Path) -> str:
        """Calculate MD5 checksum of the audio file."""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def _estimate_bit_depth(self, info) -> int:
        """Estimate bit depth from soundfile info."""
        # This is a simplified estimation
        subtype_to_bits = {
            'PCM_16': 16,
            'PCM_24': 24,
            'PCM_32': 32,
            'FLOAT': 32,
            'DOUBLE': 64
        }
        return subtype_to_bits.get(info.subtype, 16)
    
    def _validate_audio_quality(self, audio_data: Dict[str, Any], file_path: Path) -> Dict[str, Any]:
        """
        Perform comprehensive audio quality validation.
        
        Args:
            audio_data: Loaded audio data
            file_path: Original file path
            
        Returns:
            Dictionary containing validation results
        """
        samples = audio_data['samples']
        sample_rate = audio_data['sample_rate']
        duration = audio_data['duration']
        
        validation_results = {
            'file_integrity': True,
            'format_supported': True,
            'duration_reasonable': True,
            'sample_rate_adequate': True,
            'bit_depth_sufficient': True,
            'clipping_detected': 0.0,
            'dynamic_range_db': 0.0,
            'estimated_vocal_content': 0.0,
            'issues': [],
            'warnings': [],
            'recommendations': []
        }
        
        # Duration validation
        if duration < self.min_duration:
            validation_results['duration_reasonable'] = False
            validation_results['issues'].append(
                f"Recording too short: {duration:.1f}s (minimum: {self.min_duration}s)"
            )
        elif duration > self.max_duration:
            validation_results['duration_reasonable'] = False
            validation_results['issues'].append(
                f"Recording too long: {duration:.1f}s (maximum: {self.max_duration}s)"
            )
        
        # Sample rate validation
        if audio_data['original_sample_rate'] < self.min_sample_rate:
            validation_results['sample_rate_adequate'] = False
            validation_results['issues'].append(
                f"Sample rate too low: {audio_data['original_sample_rate']} Hz "
                f"(minimum: {self.min_sample_rate} Hz)"
            )
        
        # Bit depth validation
        if audio_data['bit_depth'] < self.min_bit_depth:
            validation_results['bit_depth_sufficient'] = False
            validation_results['warnings'].append(
                f"Low bit depth: {audio_data['bit_depth']} bits "
                f"(recommended: ≥{self.min_bit_depth} bits)"
            )
        
        # Clipping detection
        clipping_percent = self._detect_clipping(samples)
        validation_results['clipping_detected'] = clipping_percent
        
        if clipping_percent > self.max_clipping_percent:
            validation_results['warnings'].append(
                f"Excessive clipping detected: {clipping_percent:.1f}% "
                f"(threshold: {self.max_clipping_percent}%)"
            )
            validation_results['recommendations'].append(
                "Reduce recording level to avoid clipping"
            )
        
        # Dynamic range analysis
        dynamic_range_db = self._calculate_dynamic_range(samples)
        validation_results['dynamic_range_db'] = dynamic_range_db
        
        if dynamic_range_db < self.min_dynamic_range_db:
            validation_results['warnings'].append(
                f"Low dynamic range: {dynamic_range_db:.1f} dB "
                f"(minimum: {self.min_dynamic_range_db} dB)"
            )
            validation_results['recommendations'].append(
                "Check for excessive compression or noise"
            )
        
        # Vocal content estimation
        vocal_content = self._estimate_vocal_content(samples, sample_rate)
        validation_results['estimated_vocal_content'] = vocal_content
        
        if vocal_content < 0.3:
            validation_results['warnings'].append(
                f"Low vocal content detected: {vocal_content:.1%}"
            )
            validation_results['recommendations'].append(
                "Ensure microphone is positioned correctly for vocal recording"
            )
        
        return validation_results
    
    def _detect_clipping(self, samples: np.ndarray) -> float:
        """
        Detect clipping in audio samples.
        
        Args:
            samples: Audio samples
            
        Returns:
            Percentage of clipped samples
        """
        # Define clipping threshold (samples very close to ±1.0)
        clipping_threshold = 0.99
        
        clipped_samples = np.sum(np.abs(samples) >= clipping_threshold)
        clipping_percent = (clipped_samples / len(samples)) * 100
        
        return clipping_percent
    
    def _calculate_dynamic_range(self, samples: np.ndarray) -> float:
        """
        Calculate dynamic range of audio signal.
        
        Args:
            samples: Audio samples
            
        Returns:
            Dynamic range in dB
        """
        # Calculate RMS for signal level
        rms = np.sqrt(np.mean(samples**2))
        
        # Estimate noise floor from quietest 10% of samples
        sorted_abs_samples = np.sort(np.abs(samples))
        noise_floor_samples = sorted_abs_samples[:int(len(sorted_abs_samples) * 0.1)]
        noise_floor_rms = np.sqrt(np.mean(noise_floor_samples**2))
        
        # Avoid division by zero
        if noise_floor_rms == 0:
            return 96.0  # Theoretical maximum for 16-bit
        
        # Calculate dynamic range in dB
        dynamic_range_db = 20 * np.log10(rms / noise_floor_rms)
        
        return max(0.0, dynamic_range_db)
    
    def _estimate_vocal_content(self, samples: np.ndarray, sample_rate: int) -> float:
        """
        Estimate the amount of vocal content in the recording.
        
        Args:
            samples: Audio samples
            sample_rate: Sample rate
            
        Returns:
            Estimated vocal content (0-1)
        """
        # Compute spectral centroid and other features
        spectral_centroids = librosa.feature.spectral_centroid(
            y=samples, sr=sample_rate
        )[0]
        
        # Compute zero crossing rate
        zcr = librosa.feature.zero_crossing_rate(samples)[0]
        
        # Compute spectral rolloff
        spectral_rolloff = librosa.feature.spectral_rolloff(
            y=samples, sr=sample_rate
        )[0]
        
        # Simple heuristic for vocal content
        # Vocal content typically has:
        # - Moderate spectral centroid (not too high, not too low)
        # - Moderate zero crossing rate
        # - Appropriate spectral rolloff
        
        avg_centroid = np.mean(spectral_centroids)
        avg_zcr = np.mean(zcr)
        avg_rolloff = np.mean(spectral_rolloff)
        
        # Normalize features and compute vocal likelihood
        # These thresholds are rough estimates and could be refined
        centroid_score = 1.0 - abs(avg_centroid - 2000) / 2000  # Peak around 2kHz
        zcr_score = 1.0 - abs(avg_zcr - 0.1) / 0.1  # Peak around 0.1
        rolloff_score = 1.0 - abs(avg_rolloff - 4000) / 4000  # Peak around 4kHz
        
        # Combine scores
        vocal_content = np.mean([
            max(0, centroid_score),
            max(0, zcr_score),
            max(0, rolloff_score)
        ])
        
        return min(1.0, max(0.0, vocal_content))
    
    def _log_ingestion_results(self, audio_data: Dict[str, Any], validation_results: Dict[str, Any]) -> None:
        """Log ingestion results for debugging and monitoring."""
        
        logger.info(f"Audio ingestion completed:")
        logger.info(f"  Duration: {audio_data['duration']:.1f}s")
        logger.info(f"  Sample rate: {audio_data['sample_rate']} Hz")
        logger.info(f"  Channels: {audio_data['original_channels']} -> 1 (mono)")
        logger.info(f"  Dynamic range: {validation_results['dynamic_range_db']:.1f} dB")
        logger.info(f"  Clipping: {validation_results['clipping_detected']:.1f}%")
        logger.info(f"  Vocal content: {validation_results['estimated_vocal_content']:.1%}")
        
        if validation_results['issues']:
            logger.warning(f"Issues found: {validation_results['issues']}")
        
        if validation_results['warnings']:
            logger.warning(f"Warnings: {validation_results['warnings']}")
        
        if validation_results['recommendations']:
            logger.info(f"Recommendations: {validation_results['recommendations']}")