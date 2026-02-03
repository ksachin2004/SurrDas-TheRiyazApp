"""
Audio Pre-processing & Normalization Stage

Second stage of the audio processing pipeline. Handles amplitude normalization,
DC offset removal, silence detection, and noise profiling.
"""

import numpy as np
import librosa
from scipy import signal
from typing import Dict, Any, List, Tuple
import logging

from ..exceptions import PreprocessingError

logger = logging.getLogger(__name__)


class PreprocessingStage:
    """
    Audio pre-processing and normalization stage.
    
    Responsibilities:
    - Amplitude normalization (peak and RMS)
    - DC offset removal
    - Silence detection and segmentation
    - Background noise profiling
    - Gentle noise reduction (preserving pitch integrity)
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sample_rate = config['target_sample_rate']
        
        # Normalization parameters
        self.peak_normalization_level = config.get('peak_normalization_level', 0.9)
        self.rms_normalization_db = config.get('rms_normalization_db', -20.0)
        self.enable_rms_normalization = config.get('enable_rms_normalization', False)
        
        # DC removal parameters
        self.highpass_cutoff = config.get('highpass_cutoff_hz', 20.0)
        
        # Silence detection parameters
        self.silence_threshold_db = config.get('silence_threshold_db', -40.0)
        self.min_silence_duration = config.get('min_silence_duration_ms', 50.0) / 1000.0
        
        # Noise reduction parameters
        self.enable_noise_reduction = config.get('enable_noise_reduction', True)
        self.max_noise_reduction_db = config.get('max_noise_reduction_db', 6.0)
        self.noise_profile_duration = config.get('noise_profile_duration_s', 2.0)
        
    def process(self, audio_data: Dict[str, Any], context: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Process audio pre-processing and normalization.
        
        Args:
            audio_data: Raw audio data from ingestion stage
            context: Processing context
            
        Returns:
            Tuple of (processed_audio, preprocessing_results)
            
        Raises:
            PreprocessingError: If preprocessing fails
        """
        logger.info("Starting audio pre-processing")
        
        try:
            samples = audio_data['samples'].copy()  # Don't modify original
            
            # Step 1: DC offset removal
            samples = self._remove_dc_offset(samples)
            
            # Step 2: Peak normalization
            samples, peak_gain = self._apply_peak_normalization(samples)
            
            # Step 3: Optional RMS normalization
            rms_gain = 1.0
            if self.enable_rms_normalization:
                samples, rms_gain = self._apply_rms_normalization(samples)
            
            # Step 4: Silence detection and segmentation
            silence_segments, noise_level = self._detect_silence_and_noise(samples)
            
            # Step 5: Background noise profiling
            noise_profile = self._profile_background_noise(samples, silence_segments)
            
            # Step 6: Gentle noise reduction (if enabled and needed)
            noise_reduction_applied = 0.0
            if self.enable_noise_reduction and noise_level > self.silence_threshold_db + 10:
                samples, noise_reduction_applied = self._apply_gentle_noise_reduction(
                    samples, noise_profile
                )
            
            # Prepare processed audio data
            processed_audio = {
                'processed_samples': samples,
                'original_samples': audio_data['samples'],
                'sample_rate': self.sample_rate,
                'duration': len(samples) / self.sample_rate,
                'silence_segments': silence_segments,
                'noise_profile': noise_profile
            }
            
            # Prepare preprocessing results
            preprocessing_results = {
                'peak_gain_applied': peak_gain,
                'rms_gain_applied': rms_gain,
                'noise_level_db': noise_level,
                'noise_reduction_db': noise_reduction_applied,
                'silence_segments_count': len(silence_segments),
                'total_silence_duration': sum(seg[1] - seg[0] for seg in silence_segments),
                'dc_offset_removed': True,
                'processing_parameters': self._get_processing_parameters()
            }
            
            self._log_preprocessing_results(preprocessing_results)
            
            return processed_audio, preprocessing_results
            
        except Exception as e:
            logger.error(f"Audio preprocessing failed: {e}")
            raise PreprocessingError(f"Audio preprocessing failed: {e}") from e
    
    def _remove_dc_offset(self, samples: np.ndarray) -> np.ndarray:
        """
        Remove DC offset using high-pass filter.
        
        Args:
            samples: Audio samples
            
        Returns:
            Samples with DC offset removed
        """
        # Design high-pass filter
        nyquist = self.sample_rate / 2
        normalized_cutoff = self.highpass_cutoff / nyquist
        
        # Use a gentle high-pass filter to avoid affecting vocal fundamentals
        b, a = signal.butter(2, normalized_cutoff, btype='high')
        
        # Apply filter
        filtered_samples = signal.filtfilt(b, a, samples)
        
        logger.debug(f"DC offset removed with {self.highpass_cutoff} Hz high-pass filter")
        
        return filtered_samples
    
    def _apply_peak_normalization(self, samples: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Apply peak normalization to prevent clipping.
        
        Args:
            samples: Audio samples
            
        Returns:
            Tuple of (normalized_samples, gain_applied)
        """
        peak_level = np.max(np.abs(samples))
        
        if peak_level == 0:
            return samples, 1.0
        
        # Calculate gain to reach target peak level
        gain = self.peak_normalization_level / peak_level
        
        # Apply gain
        normalized_samples = samples * gain
        
        logger.debug(f"Peak normalization applied: gain = {gain:.3f} ({20*np.log10(gain):.1f} dB)")
        
        return normalized_samples, gain
    
    def _apply_rms_normalization(self, samples: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Apply RMS normalization for consistent analysis levels.
        
        Args:
            samples: Audio samples
            
        Returns:
            Tuple of (normalized_samples, gain_applied)
        """
        # Calculate current RMS level
        rms_level = np.sqrt(np.mean(samples**2))
        
        if rms_level == 0:
            return samples, 1.0
        
        # Calculate target RMS level from dB
        target_rms = 10**(self.rms_normalization_db / 20)
        
        # Calculate gain
        gain = target_rms / rms_level
        
        # Apply gain
        normalized_samples = samples * gain
        
        logger.debug(f"RMS normalization applied: gain = {gain:.3f} ({20*np.log10(gain):.1f} dB)")
        
        return normalized_samples, gain
    
    def _detect_silence_and_noise(self, samples: np.ndarray) -> Tuple[List[Tuple[float, float]], float]:
        """
        Detect silence segments and estimate noise level.
        
        Args:
            samples: Audio samples
            
        Returns:
            Tuple of (silence_segments, noise_level_db)
        """
        # Compute frame-wise energy
        frame_length = int(0.025 * self.sample_rate)  # 25ms frames
        hop_length = int(0.010 * self.sample_rate)    # 10ms hop
        
        # Frame the audio
        frames = librosa.util.frame(samples, frame_length=frame_length, hop_length=hop_length)
        
        # Compute RMS energy for each frame
        frame_energy = np.sqrt(np.mean(frames**2, axis=0))
        
        # Convert to dB
        frame_energy_db = 20 * np.log10(frame_energy + 1e-10)  # Add small value to avoid log(0)
        
        # Estimate noise floor from quietest frames
        sorted_energy = np.sort(frame_energy_db)
        noise_floor_db = np.mean(sorted_energy[:int(len(sorted_energy) * 0.1)])  # Bottom 10%
        
        # Set silence threshold relative to noise floor
        silence_threshold = noise_floor_db + 6  # 6 dB above noise floor
        
        # Find silence segments
        silence_mask = frame_energy_db < silence_threshold
        
        # Convert frame indices to time segments
        silence_segments = []
        in_silence = False
        silence_start = 0
        
        frame_times = np.arange(len(silence_mask)) * hop_length / self.sample_rate
        
        for i, is_silent in enumerate(silence_mask):
            if is_silent and not in_silence:
                # Start of silence
                silence_start = frame_times[i]
                in_silence = True
            elif not is_silent and in_silence:
                # End of silence
                silence_end = frame_times[i]
                silence_duration = silence_end - silence_start
                
                # Only keep silence segments longer than minimum duration
                if silence_duration >= self.min_silence_duration:
                    silence_segments.append((silence_start, silence_end))
                
                in_silence = False
        
        # Handle case where recording ends in silence
        if in_silence:
            silence_end = len(samples) / self.sample_rate
            silence_duration = silence_end - silence_start
            if silence_duration >= self.min_silence_duration:
                silence_segments.append((silence_start, silence_end))
        
        logger.debug(f"Detected {len(silence_segments)} silence segments, noise floor: {noise_floor_db:.1f} dB")
        
        return silence_segments, noise_floor_db
    
    def _profile_background_noise(self, samples: np.ndarray, silence_segments: List[Tuple[float, float]]) -> Dict[str, Any]:
        """
        Profile background noise characteristics.
        
        Args:
            samples: Audio samples
            silence_segments: List of (start_time, end_time) tuples
            
        Returns:
            Dictionary containing noise profile information
        """
        if not silence_segments:
            return {'type': 'none', 'level_db': -60.0, 'spectral_profile': None}
        
        # Extract noise samples from silence segments
        noise_samples = []
        
        for start_time, end_time in silence_segments:
            start_idx = int(start_time * self.sample_rate)
            end_idx = int(end_time * self.sample_rate)
            
            # Limit noise profile duration
            max_samples = int(self.noise_profile_duration * self.sample_rate)
            if end_idx - start_idx > max_samples:
                end_idx = start_idx + max_samples
            
            noise_samples.extend(samples[start_idx:end_idx])
        
        if not noise_samples:
            return {'type': 'none', 'level_db': -60.0, 'spectral_profile': None}
        
        noise_samples = np.array(noise_samples)
        
        # Compute noise characteristics
        noise_rms = np.sqrt(np.mean(noise_samples**2))
        noise_level_db = 20 * np.log10(noise_rms + 1e-10)
        
        # Compute spectral profile
        if len(noise_samples) > 1024:
            noise_spectrum = np.abs(np.fft.rfft(noise_samples[:1024]))
            spectral_profile = noise_spectrum / np.sum(noise_spectrum)
        else:
            spectral_profile = None
        
        # Classify noise type (simplified)
        noise_type = self._classify_noise_type(noise_samples, spectral_profile)
        
        noise_profile = {
            'type': noise_type,
            'level_db': noise_level_db,
            'rms': noise_rms,
            'spectral_profile': spectral_profile,
            'sample_count': len(noise_samples)
        }
        
        logger.debug(f"Noise profile: {noise_type}, {noise_level_db:.1f} dB")
        
        return noise_profile
    
    def _classify_noise_type(self, noise_samples: np.ndarray, spectral_profile: np.ndarray) -> str:
        """
        Classify the type of background noise.
        
        Args:
            noise_samples: Noise samples
            spectral_profile: Normalized spectral profile
            
        Returns:
            Noise type classification
        """
        if spectral_profile is None:
            return 'unknown'
        
        # Simple heuristics for noise classification
        low_freq_energy = np.sum(spectral_profile[:len(spectral_profile)//4])
        high_freq_energy = np.sum(spectral_profile[3*len(spectral_profile)//4:])
        
        if low_freq_energy > 0.6:
            return 'low_frequency'  # Fan, AC, rumble
        elif high_freq_energy > 0.4:
            return 'high_frequency'  # Hiss, electronic noise
        else:
            return 'broadband'  # General environmental noise
    
    def _apply_gentle_noise_reduction(self, samples: np.ndarray, noise_profile: Dict[str, Any]) -> Tuple[np.ndarray, float]:
        """
        Apply gentle noise reduction that preserves pitch integrity.
        
        Args:
            samples: Audio samples
            noise_profile: Background noise profile
            
        Returns:
            Tuple of (processed_samples, reduction_applied_db)
        """
        if noise_profile['spectral_profile'] is None:
            return samples, 0.0
        
        # Use spectral subtraction with conservative parameters
        # This is a simplified implementation - a full version would be more sophisticated
        
        # Compute STFT
        stft = librosa.stft(samples, hop_length=512, n_fft=1024)
        magnitude = np.abs(stft)
        phase = np.angle(stft)
        
        # Estimate noise spectrum (simplified)
        noise_spectrum = noise_profile['spectral_profile'][:magnitude.shape[0]]
        noise_level = noise_profile['rms']
        
        # Apply spectral subtraction
        alpha = min(2.0, self.max_noise_reduction_db / 6.0)  # Subtraction factor
        
        # Subtract noise spectrum
        clean_magnitude = magnitude - alpha * noise_level * noise_spectrum[:, np.newaxis]
        
        # Apply floor to prevent over-subtraction
        floor_factor = 0.1  # Keep at least 10% of original signal
        clean_magnitude = np.maximum(clean_magnitude, floor_factor * magnitude)
        
        # Reconstruct signal
        clean_stft = clean_magnitude * np.exp(1j * phase)
        clean_samples = librosa.istft(clean_stft, hop_length=512)
        
        # Calculate actual reduction applied
        original_rms = np.sqrt(np.mean(samples**2))
        clean_rms = np.sqrt(np.mean(clean_samples**2))
        
        if original_rms > 0:
            reduction_db = 20 * np.log10(original_rms / (clean_rms + 1e-10))
        else:
            reduction_db = 0.0
        
        # Limit reduction to maximum allowed
        if reduction_db > self.max_noise_reduction_db:
            # Scale back the reduction
            scale_factor = 10**((reduction_db - self.max_noise_reduction_db) / 20)
            clean_samples = clean_samples * scale_factor
            reduction_db = self.max_noise_reduction_db
        
        logger.debug(f"Gentle noise reduction applied: {reduction_db:.1f} dB")
        
        return clean_samples, reduction_db
    
    def _get_processing_parameters(self) -> Dict[str, Any]:
        """Get current processing parameters for metadata."""
        return {
            'peak_normalization_level': self.peak_normalization_level,
            'rms_normalization_db': self.rms_normalization_db,
            'enable_rms_normalization': self.enable_rms_normalization,
            'highpass_cutoff_hz': self.highpass_cutoff,
            'silence_threshold_db': self.silence_threshold_db,
            'min_silence_duration_ms': self.min_silence_duration * 1000,
            'enable_noise_reduction': self.enable_noise_reduction,
            'max_noise_reduction_db': self.max_noise_reduction_db
        }
    
    def _log_preprocessing_results(self, results: Dict[str, Any]) -> None:
        """Log preprocessing results for monitoring."""
        
        logger.info("Audio preprocessing completed:")
        logger.info(f"  Peak gain applied: {20*np.log10(results['peak_gain_applied']):.1f} dB")
        
        if results['rms_gain_applied'] != 1.0:
            logger.info(f"  RMS gain applied: {20*np.log10(results['rms_gain_applied']):.1f} dB")
        
        logger.info(f"  Noise level: {results['noise_level_db']:.1f} dB")
        logger.info(f"  Noise reduction: {results['noise_reduction_db']:.1f} dB")
        logger.info(f"  Silence segments: {results['silence_segments_count']}")
        logger.info(f"  Total silence: {results['total_silence_duration']:.1f}s")