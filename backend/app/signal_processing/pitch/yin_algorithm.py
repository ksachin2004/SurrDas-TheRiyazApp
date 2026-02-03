"""
YIN pitch detection algorithm implementation.

Implements the YIN algorithm for fundamental frequency estimation
as described in "YIN, a fundamental frequency estimator for speech and music"
by Alain de Cheveigné and Hideki Kawahara.
"""

from typing import Dict, List

import numpy as np

from ...core import get_logger
from .base import PitchDetectionAlgorithm, PitchDetectionResult, PitchEstimate

logger = get_logger("signal_processing.pitch.yin")


class YINPitchDetector(PitchDetectionAlgorithm):
    """
    YIN pitch detection algorithm implementation.
    
    The YIN algorithm uses autocorrelation with cumulative mean normalized
    difference function to estimate fundamental frequency.
    """
    
    def __init__(
        self,
        sample_rate: int,
        hop_size: int = 512,
        window_size: int = 2048,
        threshold: float = 0.1,
        min_frequency: float = 80.0,
        max_frequency: float = 800.0
    ):
        """
        Initialize YIN pitch detector.
        
        Args:
            sample_rate: Audio sample rate in Hz
            hop_size: Hop size in samples
            window_size: Analysis window size in samples
            threshold: YIN threshold for pitch detection
            min_frequency: Minimum detectable frequency in Hz
            max_frequency: Maximum detectable frequency in Hz
        """
        super().__init__(sample_rate, hop_size)
        self.window_size = window_size
        self.threshold = threshold
        self.min_frequency = min_frequency
        self.max_frequency = max_frequency
        
        # Calculate lag bounds from frequency bounds
        self.min_lag = int(sample_rate / max_frequency)
        self.max_lag = int(sample_rate / min_frequency)
        self.max_lag = min(self.max_lag, window_size // 2)
        
        logger.info(
            f"Initialized YIN detector: window={window_size}, "
            f"threshold={threshold}, freq_range={min_frequency}-{max_frequency}Hz"
        )
    
    def detect_pitch(self, audio: np.ndarray) -> PitchDetectionResult:
        """
        Detect pitch using YIN algorithm.
        
        Args:
            audio: Audio signal as numpy array (mono, float32)
            
        Returns:
            Pitch detection result with YIN estimates
        """
        self._validate_audio(audio)
        
        # Calculate number of frames
        num_frames = (len(audio) - self.window_size) // self.hop_size + 1
        
        if num_frames <= 0:
            raise ValueError("Audio too short for analysis")
        
        estimates = []
        timestamps = self._calculate_timestamps(num_frames)
        
        # Process each frame
        for frame_idx in range(num_frames):
            start_sample = frame_idx * self.hop_size
            end_sample = start_sample + self.window_size
            frame = audio[start_sample:end_sample]
            
            # Apply YIN algorithm to frame
            frequency, confidence = self._yin_pitch_estimate(frame)
            
            estimate = PitchEstimate(
                frequency_hz=frequency,
                confidence=confidence,
                timestamp_seconds=timestamps[frame_idx],
                algorithm="YIN",
                metadata={
                    'frame_index': frame_idx,
                    'window_size': self.window_size,
                    'threshold': self.threshold
                }
            )
            estimates.append(estimate)
        
        # Calculate quality metrics
        quality_metrics = self._calculate_quality_metrics(estimates)
        
        return PitchDetectionResult(
            estimates=estimates,
            sample_rate=self.sample_rate,
            hop_size=self.hop_size,
            window_size=self.window_size,
            algorithm_version=f"YIN-{self.version}",
            processing_metadata={
                'threshold': self.threshold,
                'frequency_range': (self.min_frequency, self.max_frequency),
                'lag_range': (self.min_lag, self.max_lag)
            },
            quality_metrics=quality_metrics
        )
    
    def _yin_pitch_estimate(self, frame: np.ndarray) -> tuple[float, float]:
        """
        Estimate pitch for a single frame using YIN algorithm.
        
        Args:
            frame: Audio frame for analysis
            
        Returns:
            Tuple of (frequency_hz, confidence)
        """
        # Step 1: Calculate difference function
        diff_function = self._difference_function(frame)
        
        # Step 2: Calculate cumulative mean normalized difference function
        cmnd_function = self._cumulative_mean_normalized_difference(diff_function)
        
        # Step 3: Find absolute threshold
        tau = self._absolute_threshold(cmnd_function)
        
        if tau == -1:
            # No pitch detected
            return 0.0, 0.0
        
        # Step 4: Parabolic interpolation for better frequency estimate
        frequency = self._parabolic_interpolation(cmnd_function, tau)
        
        # Step 5: Calculate confidence based on CMND value
        confidence = max(0.0, 1.0 - cmnd_function[tau])
        
        return frequency, confidence
    
    def _difference_function(self, frame: np.ndarray) -> np.ndarray:
        """
        Calculate the difference function (step 1 of YIN).
        
        Args:
            frame: Audio frame
            
        Returns:
            Difference function array
        """
        frame_length = len(frame)
        diff_function = np.zeros(self.max_lag + 1)
        
        for tau in range(1, self.max_lag + 1):
            for j in range(frame_length - self.max_lag):
                diff_function[tau] += (frame[j] - frame[j + tau]) ** 2
        
        return diff_function
    
    def _cumulative_mean_normalized_difference(
        self, 
        diff_function: np.ndarray
    ) -> np.ndarray:
        """
        Calculate cumulative mean normalized difference function (step 2 of YIN).
        
        Args:
            diff_function: Difference function from step 1
            
        Returns:
            CMND function array
        """
        cmnd_function = np.ones_like(diff_function)
        cmnd_function[0] = 1.0
        
        cumulative_sum = 0.0
        for tau in range(1, len(diff_function)):
            cumulative_sum += diff_function[tau]
            if cumulative_sum == 0:
                cmnd_function[tau] = 1.0
            else:
                cmnd_function[tau] = diff_function[tau] * tau / cumulative_sum
        
        return cmnd_function
    
    def _absolute_threshold(self, cmnd_function: np.ndarray) -> int:
        """
        Find the absolute threshold (step 3 of YIN).
        
        Args:
            cmnd_function: CMND function from step 2
            
        Returns:
            Lag value (tau) or -1 if no pitch detected
        """
        # Start search from minimum lag
        for tau in range(self.min_lag, len(cmnd_function)):
            if cmnd_function[tau] < self.threshold:
                # Find local minimum
                while tau + 1 < len(cmnd_function) and cmnd_function[tau + 1] < cmnd_function[tau]:
                    tau += 1
                return tau
        
        return -1  # No pitch detected
    
    def _parabolic_interpolation(self, cmnd_function: np.ndarray, tau: int) -> float:
        """
        Parabolic interpolation for better frequency estimate (step 4 of YIN).
        
        Args:
            cmnd_function: CMND function
            tau: Lag value from absolute threshold
            
        Returns:
            Interpolated frequency in Hz
        """
        if tau == 0 or tau >= len(cmnd_function) - 1:
            return self.sample_rate / tau if tau > 0 else 0.0
        
        # Parabolic interpolation
        x0, x1, x2 = tau - 1, tau, tau + 1
        y0, y1, y2 = cmnd_function[x0], cmnd_function[x1], cmnd_function[x2]
        
        # Find vertex of parabola
        a = (y0 - 2 * y1 + y2) / 2
        b = (y2 - y0) / 2
        
        if abs(a) < 1e-10:
            # Linear case
            tau_interpolated = tau
        else:
            tau_interpolated = tau - b / (2 * a)
        
        # Convert to frequency
        if tau_interpolated <= 0:
            return 0.0
        
        return self.sample_rate / tau_interpolated
    
    def _calculate_quality_metrics(self, estimates: List[PitchEstimate]) -> Dict[str, float]:
        """
        Calculate quality metrics for the pitch detection result.
        
        Args:
            estimates: List of pitch estimates
            
        Returns:
            Dictionary of quality metrics
        """
        if not estimates:
            return {'mean_confidence': 0.0, 'voiced_ratio': 0.0}
        
        confidences = [est.confidence for est in estimates]
        frequencies = [est.frequency_hz for est in estimates if est.frequency_hz > 0]
        
        mean_confidence = np.mean(confidences)
        voiced_ratio = len(frequencies) / len(estimates)
        
        return {
            'mean_confidence': float(mean_confidence),
            'voiced_ratio': float(voiced_ratio),
            'total_frames': len(estimates),
            'voiced_frames': len(frequencies)
        }
    
    def get_algorithm_info(self) -> Dict[str, any]:
        """
        Get YIN algorithm information and parameters.
        
        Returns:
            Dictionary with algorithm metadata
        """
        return {
            'name': 'YIN',
            'version': self.version,
            'description': 'YIN fundamental frequency estimator',
            'parameters': {
                'sample_rate': self.sample_rate,
                'hop_size': self.hop_size,
                'window_size': self.window_size,
                'threshold': self.threshold,
                'min_frequency': self.min_frequency,
                'max_frequency': self.max_frequency,
                'min_lag': self.min_lag,
                'max_lag': self.max_lag
            },
            'reference': 'de Cheveigné, A., & Kawahara, H. (2002). YIN, a fundamental frequency estimator for speech and music.'
        }