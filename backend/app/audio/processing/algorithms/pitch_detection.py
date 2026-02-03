"""
Pitch Detection Algorithms

Implementation of multiple pitch detection algorithms for robust
consensus-based pitch tracking in Indian classical music.
"""

import numpy as np
import librosa
from abc import ABC, abstractmethod
from typing import Tuple, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class BasePitchDetector(ABC):
    """Base class for pitch detection algorithms."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sample_rate = config['target_sample_rate']
        self.frame_size = config['frame_size']
        self.hop_length = config['hop_length']
        self.frequency_range = config['frequency_range']
        
    @abstractmethod
    def detect_pitch(self, audio: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Detect pitch in audio signal.
        
        Args:
            audio: Audio signal as numpy array
            
        Returns:
            Tuple of (frequencies, confidences) arrays
        """
        pass
    
    def _validate_frequency_range(self, frequencies: np.ndarray) -> np.ndarray:
        """Validate frequencies are within expected vocal range."""
        min_freq, max_freq = self.frequency_range
        
        # Set out-of-range frequencies to 0 (unvoiced)
        valid_mask = (frequencies >= min_freq) & (frequencies <= max_freq)
        frequencies = np.where(valid_mask, frequencies, 0)
        
        return frequencies


class PyinPitchDetector(BasePitchDetector):
    """
    pYIN (Probabilistic YIN) pitch detection algorithm.
    
    Primary algorithm for pitch detection due to its probabilistic output
    and robust performance on vocal audio with vibrato and ornaments.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.threshold = config.get('pyin_threshold', 0.1)
        self.resolution = config.get('pyin_resolution', 0.1)  # cents resolution
        
    def detect_pitch(self, audio: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Detect pitch using pYIN algorithm.
        
        Args:
            audio: Audio signal
            
        Returns:
            Tuple of (frequencies, confidences)
        """
        try:
            # Use librosa's pyin implementation
            frequencies, voiced_flag, voiced_probs = librosa.pyin(
                audio,
                fmin=self.frequency_range[0],
                fmax=self.frequency_range[1],
                sr=self.sample_rate,
                frame_length=self.frame_size,
                hop_length=self.hop_length,
                threshold=self.threshold,
                resolution=self.resolution
            )
            
            # Convert NaN to 0 for unvoiced frames
            frequencies = np.nan_to_num(frequencies, nan=0.0)
            
            # Use voiced probabilities as confidence scores
            confidences = voiced_probs
            
            # Validate frequency range
            frequencies = self._validate_frequency_range(frequencies)
            
            # Set confidence to 0 for out-of-range frequencies
            confidences = np.where(frequencies > 0, confidences, 0)
            
            logger.debug(f"pYIN detected {np.sum(frequencies > 0)} voiced frames out of {len(frequencies)}")
            
            return frequencies, confidences
            
        except Exception as e:
            logger.error(f"pYIN pitch detection failed: {e}")
            # Return zeros if detection fails
            num_frames = len(audio) // self.hop_length + 1
            return np.zeros(num_frames), np.zeros(num_frames)


class YinPitchDetector(BasePitchDetector):
    """
    YIN pitch detection algorithm.
    
    Secondary algorithm for cross-validation and consensus building.
    Provides different algorithmic approach for robustness.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.threshold = config.get('yin_threshold', 0.15)
        
    def detect_pitch(self, audio: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Detect pitch using YIN algorithm.
        
        Args:
            audio: Audio signal
            
        Returns:
            Tuple of (frequencies, confidences)
        """
        try:
            # Use librosa's yin implementation
            frequencies = librosa.yin(
                audio,
                fmin=self.frequency_range[0],
                fmax=self.frequency_range[1],
                sr=self.sample_rate,
                frame_length=self.frame_size,
                hop_length=self.hop_length,
                threshold=self.threshold
            )
            
            # Convert NaN to 0 for unvoiced frames
            frequencies = np.nan_to_num(frequencies, nan=0.0)
            
            # YIN doesn't provide confidence directly, estimate from periodicity
            confidences = self._estimate_yin_confidence(audio, frequencies)
            
            # Validate frequency range
            frequencies = self._validate_frequency_range(frequencies)
            
            # Set confidence to 0 for out-of-range frequencies
            confidences = np.where(frequencies > 0, confidences, 0)
            
            logger.debug(f"YIN detected {np.sum(frequencies > 0)} voiced frames out of {len(frequencies)}")
            
            return frequencies, confidences
            
        except Exception as e:
            logger.error(f"YIN pitch detection failed: {e}")
            # Return zeros if detection fails
            num_frames = len(audio) // self.hop_length + 1
            return np.zeros(num_frames), np.zeros(num_frames)
    
    def _estimate_yin_confidence(self, audio: np.ndarray, frequencies: np.ndarray) -> np.ndarray:
        """
        Estimate confidence scores for YIN results.
        
        Since YIN doesn't provide confidence directly, we estimate it
        based on the strength of the detected periodicity.
        """
        confidences = np.zeros_like(frequencies)
        
        # Simple heuristic: higher confidence for more stable frequencies
        for i, freq in enumerate(frequencies):
            if freq > 0:
                # Estimate confidence based on local frequency stability
                window_start = max(0, i - 2)
                window_end = min(len(frequencies), i + 3)
                local_freqs = frequencies[window_start:window_end]
                local_freqs = local_freqs[local_freqs > 0]
                
                if len(local_freqs) > 1:
                    stability = 1.0 / (1.0 + np.std(local_freqs) / np.mean(local_freqs))
                    confidences[i] = min(0.9, stability)  # Cap at 0.9 since it's estimated
                else:
                    confidences[i] = 0.5  # Default moderate confidence
        
        return confidences


class AutocorrelationPitchDetector(BasePitchDetector):
    """
    Autocorrelation-based pitch detection algorithm.
    
    Tertiary algorithm for additional validation and octave error detection.
    Simple, transparent algorithm that can be fully understood and debugged.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.min_period = int(self.sample_rate / self.frequency_range[1])
        self.max_period = int(self.sample_rate / self.frequency_range[0])
        
    def detect_pitch(self, audio: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Detect pitch using autocorrelation method.
        
        Args:
            audio: Audio signal
            
        Returns:
            Tuple of (frequencies, confidences)
        """
        try:
            # Frame the audio
            frames = librosa.util.frame(
                audio, 
                frame_length=self.frame_size,
                hop_length=self.hop_length,
                axis=0
            )
            
            frequencies = []
            confidences = []
            
            for frame in frames.T:
                freq, conf = self._autocorrelation_pitch(frame)
                frequencies.append(freq)
                confidences.append(conf)
            
            frequencies = np.array(frequencies)
            confidences = np.array(confidences)
            
            # Validate frequency range
            frequencies = self._validate_frequency_range(frequencies)
            
            # Set confidence to 0 for out-of-range frequencies
            confidences = np.where(frequencies > 0, confidences, 0)
            
            logger.debug(f"Autocorrelation detected {np.sum(frequencies > 0)} voiced frames out of {len(frequencies)}")
            
            return frequencies, confidences
            
        except Exception as e:
            logger.error(f"Autocorrelation pitch detection failed: {e}")
            # Return zeros if detection fails
            num_frames = len(audio) // self.hop_length + 1
            return np.zeros(num_frames), np.zeros(num_frames)
    
    def _autocorrelation_pitch(self, frame: np.ndarray) -> Tuple[float, float]:
        """
        Detect pitch in a single frame using autocorrelation.
        
        Args:
            frame: Audio frame
            
        Returns:
            Tuple of (frequency, confidence)
        """
        # Apply window to reduce spectral leakage
        windowed_frame = frame * np.hanning(len(frame))
        
        # Compute autocorrelation
        autocorr = np.correlate(windowed_frame, windowed_frame, mode='full')
        autocorr = autocorr[len(autocorr)//2:]
        
        # Normalize
        if autocorr[0] > 0:
            autocorr = autocorr / autocorr[0]
        else:
            return 0.0, 0.0
        
        # Find peaks in the valid period range
        valid_autocorr = autocorr[self.min_period:self.max_period]
        
        if len(valid_autocorr) == 0:
            return 0.0, 0.0
        
        # Find the maximum peak
        peak_idx = np.argmax(valid_autocorr)
        peak_value = valid_autocorr[peak_idx]
        
        # Confidence based on peak strength
        confidence = max(0.0, min(1.0, peak_value))
        
        # Only return frequency if confidence is reasonable
        if confidence < 0.3:
            return 0.0, 0.0
        
        # Convert period to frequency with parabolic interpolation
        period = peak_idx + self.min_period
        
        # Parabolic interpolation for sub-sample accuracy
        if 0 < peak_idx < len(valid_autocorr) - 1:
            y1, y2, y3 = valid_autocorr[peak_idx-1:peak_idx+2]
            x0 = 0.5 * (y3 - y1) / (2*y2 - y1 - y3)
            period = period + x0
        
        frequency = self.sample_rate / period
        
        return frequency, confidence