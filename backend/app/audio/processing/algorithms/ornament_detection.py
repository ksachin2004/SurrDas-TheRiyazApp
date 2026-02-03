"""
Ornament Detection Algorithms

Specialized algorithms for detecting and analyzing Indian classical music ornaments
including meend (glides) and gamak (oscillations).
"""

import numpy as np
from typing import List, Dict, Any, Tuple
import logging

logger = logging.getLogger(__name__)


class OrnamentDetector:
    """Base class for ornament detection algorithms."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sample_rate = config['target_sample_rate']
        self.hop_length = config['hop_length']
        self.frame_duration = self.hop_length / self.sample_rate


class MeendDetector(OrnamentDetector):
    """
    Detector for meend (glide) ornaments.
    
    Meend is characterized by smooth, continuous pitch movement
    between two stable pitch points.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.min_duration = config.get('meend_min_duration', 0.2)
        self.min_range = config.get('meend_min_range', 100)  # cents
        self.smoothness_threshold = config.get('meend_smoothness_threshold', 0.8)
    
    def detect_meend(self, pitch_contour: np.ndarray, timestamps: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect meend ornaments in pitch contour.
        
        Args:
            pitch_contour: Pitch values in cents
            timestamps: Corresponding timestamps
            
        Returns:
            List of detected meend segments
        """
        meend_segments = []
        
        if len(pitch_contour) < 5:
            return meend_segments
        
        # Find continuous segments with significant pitch movement
        segments = self._find_pitch_movement_segments(pitch_contour, timestamps)
        
        for segment in segments:
            if self._is_meend_candidate(segment):
                meend_info = self._analyze_meend_characteristics(segment)
                meend_segments.append(meend_info)
        
        return meend_segments
    
    def _find_pitch_movement_segments(self, pitch_contour: np.ndarray, 
                                    timestamps: np.ndarray) -> List[Dict[str, Any]]:
        """Find segments with continuous pitch movement."""
        segments = []
        
        # Calculate pitch derivatives to find movement regions
        pitch_diff = np.diff(pitch_contour)
        
        # Find regions with consistent pitch direction
        movement_threshold = 10  # cents per frame
        
        in_movement = False
        segment_start = 0
        
        for i, diff in enumerate(pitch_diff):
            if abs(diff) > movement_threshold and not in_movement:
                segment_start = i
                in_movement = True
            elif abs(diff) <= movement_threshold and in_movement:
                segment_end = i + 1
                
                # Check if segment is long enough
                duration = timestamps[segment_end] - timestamps[segment_start]
                if duration >= self.min_duration:
                    segments.append({
                        'start_idx': segment_start,
                        'end_idx': segment_end,
                        'start_time': timestamps[segment_start],
                        'end_time': timestamps[segment_end],
                        'duration': duration,
                        'pitch_values': pitch_contour[segment_start:segment_end]
                    })
                
                in_movement = False
        
        return segments
    
    def _is_meend_candidate(self, segment: Dict[str, Any]) -> bool:
        """Check if segment qualifies as a meend candidate."""
        pitch_values = segment['pitch_values']
        
        # Check duration
        if segment['duration'] < self.min_duration:
            return False
        
        # Check pitch range
        pitch_range = np.max(pitch_values) - np.min(pitch_values)
        if pitch_range < self.min_range:
            return False
        
        # Check smoothness (linear fit quality)
        if len(pitch_values) < 3:
            return False
        
        x = np.arange(len(pitch_values))
        coeffs = np.polyfit(x, pitch_values, 1)
        predicted = np.polyval(coeffs, x)
        
        ss_res = np.sum((pitch_values - predicted) ** 2)
        ss_tot = np.sum((pitch_values - np.mean(pitch_values)) ** 2)
        
        if ss_tot == 0:
            return False
        
        r_squared = 1 - (ss_res / ss_tot)
        
        return r_squared >= self.smoothness_threshold
    
    def _analyze_meend_characteristics(self, segment: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze characteristics of a meend segment."""
        pitch_values = segment['pitch_values']
        
        start_pitch = pitch_values[0]
        end_pitch = pitch_values[-1]
        duration = segment['duration']
        
        # Calculate glide rate
        rate = (end_pitch - start_pitch) / duration  # cents per second
        
        # Calculate smoothness
        x = np.arange(len(pitch_values))
        coeffs = np.polyfit(x, pitch_values, 1)
        predicted = np.polyval(coeffs, x)
        
        ss_res = np.sum((pitch_values - predicted) ** 2)
        ss_tot = np.sum((pitch_values - np.mean(pitch_values)) ** 2)
        smoothness = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        return {
            'type': 'meend',
            'start_time': segment['start_time'],
            'end_time': segment['end_time'],
            'duration': duration,
            'start_pitch': start_pitch,
            'end_pitch': end_pitch,
            'rate': rate,
            'smoothness': smoothness,
            'pitch_range': end_pitch - start_pitch
        }


class GamakDetector(OrnamentDetector):
    """
    Detector for gamak (oscillatory) ornaments.
    
    Gamak is characterized by rapid, controlled oscillations
    around a central pitch.
    """
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.min_cycles = config.get('gamak_min_cycles', 2)
        self.freq_range = config.get('gamak_freq_range', (2, 8))  # Hz
        self.min_amplitude = config.get('gamak_min_amplitude', 20)  # cents
    
    def detect_gamak(self, pitch_contour: np.ndarray, timestamps: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect gamak ornaments in pitch contour.
        
        Args:
            pitch_contour: Pitch values in cents
            timestamps: Corresponding timestamps
            
        Returns:
            List of detected gamak segments
        """
        gamak_segments = []
        
        if len(pitch_contour) < 10:
            return gamak_segments
        
        # Find oscillatory regions
        oscillatory_segments = self._find_oscillatory_segments(pitch_contour, timestamps)
        
        for segment in oscillatory_segments:
            if self._is_gamak_candidate(segment):
                gamak_info = self._analyze_gamak_characteristics(segment)
                gamak_segments.append(gamak_info)
        
        return gamak_segments
    
    def _find_oscillatory_segments(self, pitch_contour: np.ndarray, 
                                 timestamps: np.ndarray) -> List[Dict[str, Any]]:
        """Find segments with oscillatory patterns."""
        segments = []
        
        # Use sliding window to find oscillatory regions
        window_size = int(2.0 / self.frame_duration)  # 2-second windows
        overlap = window_size // 2
        
        for i in range(0, len(pitch_contour) - window_size, overlap):
            window_pitch = pitch_contour[i:i + window_size]
            window_times = timestamps[i:i + window_size]
            
            if self._has_oscillatory_pattern(window_pitch):
                segments.append({
                    'start_idx': i,
                    'end_idx': i + window_size,
                    'start_time': window_times[0],
                    'end_time': window_times[-1],
                    'duration': window_times[-1] - window_times[0],
                    'pitch_values': window_pitch
                })
        
        # Merge overlapping segments
        merged_segments = self._merge_overlapping_segments(segments)
        
        return merged_segments
    
    def _has_oscillatory_pattern(self, pitch_values: np.ndarray) -> bool:
        """Check if pitch pattern has oscillatory characteristics."""
        if len(pitch_values) < 10:
            return False
        
        # Remove trend
        detrended = pitch_values - np.mean(pitch_values)
        
        # Count zero crossings
        zero_crossings = np.sum(np.diff(np.sign(detrended)) != 0)
        
        # Estimate oscillation rate
        duration = len(pitch_values) * self.frame_duration
        oscillation_rate = zero_crossings / (2 * duration)  # Hz
        
        # Check amplitude
        amplitude = np.std(pitch_values) * 2  # Approximate peak-to-peak
        
        return (self.freq_range[0] <= oscillation_rate <= self.freq_range[1] and
                amplitude >= self.min_amplitude)
    
    def _merge_overlapping_segments(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Merge overlapping oscillatory segments."""
        if not segments:
            return segments
        
        # Sort by start time
        segments.sort(key=lambda x: x['start_time'])
        
        merged = [segments[0]]
        
        for current in segments[1:]:
            last_merged = merged[-1]
            
            # Check for overlap
            if current['start_time'] <= last_merged['end_time']:
                # Merge segments
                last_merged['end_idx'] = current['end_idx']
                last_merged['end_time'] = current['end_time']
                last_merged['duration'] = last_merged['end_time'] - last_merged['start_time']
                
                # Combine pitch values
                start_idx = last_merged['start_idx']
                end_idx = current['end_idx']
                # Note: This assumes access to original pitch contour
                # In practice, you'd need to reconstruct from indices
            else:
                merged.append(current)
        
        return merged
    
    def _is_gamak_candidate(self, segment: Dict[str, Any]) -> bool:
        """Check if segment qualifies as a gamak candidate."""
        pitch_values = segment['pitch_values']
        duration = segment['duration']
        
        # Check minimum duration
        if duration < 0.5:  # At least 0.5 seconds
            return False
        
        # Check for sufficient oscillation cycles
        detrended = pitch_values - np.mean(pitch_values)
        zero_crossings = np.sum(np.diff(np.sign(detrended)) != 0)
        cycles = zero_crossings / 2
        
        if cycles < self.min_cycles:
            return False
        
        # Check amplitude
        amplitude = np.std(pitch_values) * 2
        if amplitude < self.min_amplitude:
            return False
        
        return True
    
    def _analyze_gamak_characteristics(self, segment: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze characteristics of a gamak segment."""
        pitch_values = segment['pitch_values']
        duration = segment['duration']
        
        center_pitch = np.mean(pitch_values)
        amplitude = np.std(pitch_values) * 2  # Approximate peak-to-peak
        
        # Estimate oscillation rate using autocorrelation
        oscillation_rate = self._estimate_oscillation_rate(pitch_values)
        
        # Calculate regularity
        regularity = self._calculate_regularity(pitch_values, oscillation_rate)
        
        return {
            'type': 'gamak',
            'start_time': segment['start_time'],
            'end_time': segment['end_time'],
            'duration': duration,
            'center_pitch': center_pitch,
            'oscillation_rate': oscillation_rate,
            'amplitude': amplitude,
            'regularity': regularity
        }
    
    def _estimate_oscillation_rate(self, pitch_values: np.ndarray) -> float:
        """Estimate oscillation rate using autocorrelation."""
        if len(pitch_values) < 10:
            return 0.0
        
        # Remove DC component
        detrended = pitch_values - np.mean(pitch_values)
        
        # Compute autocorrelation
        autocorr = np.correlate(detrended, detrended, mode='full')
        autocorr = autocorr[len(autocorr)//2:]
        
        # Normalize
        if autocorr[0] > 0:
            autocorr = autocorr / autocorr[0]
        else:
            return 0.0
        
        # Find first significant peak
        min_period_samples = int(1.0 / (self.freq_range[1] * self.frame_duration))
        max_period_samples = int(1.0 / (self.freq_range[0] * self.frame_duration))
        
        if max_period_samples >= len(autocorr):
            max_period_samples = len(autocorr) - 1
        
        if min_period_samples >= max_period_samples:
            return 0.0
        
        search_region = autocorr[min_period_samples:max_period_samples]
        
        if len(search_region) == 0:
            return 0.0
        
        peak_idx = np.argmax(search_region) + min_period_samples
        period_samples = peak_idx
        
        # Convert to frequency
        period_seconds = period_samples * self.frame_duration
        oscillation_rate = 1.0 / period_seconds if period_seconds > 0 else 0.0
        
        return oscillation_rate
    
    def _calculate_regularity(self, pitch_values: np.ndarray, oscillation_rate: float) -> float:
        """Calculate regularity of oscillation pattern."""
        if oscillation_rate <= 0 or len(pitch_values) < 10:
            return 0.0
        
        # Find zero crossings
        detrended = pitch_values - np.mean(pitch_values)
        zero_crossings = []
        
        for i in range(1, len(detrended)):
            if detrended[i-1] * detrended[i] < 0:
                zero_crossings.append(i)
        
        if len(zero_crossings) < 4:
            return 0.0
        
        # Calculate periods between zero crossings
        periods = []
        for i in range(2, len(zero_crossings), 2):
            period = zero_crossings[i] - zero_crossings[i-2]
            periods.append(period)
        
        if not periods:
            return 0.0
        
        # Calculate regularity as inverse of coefficient of variation
        mean_period = np.mean(periods)
        std_period = np.std(periods)
        
        if mean_period == 0:
            return 0.0
        
        cv = std_period / mean_period
        regularity = 1.0 / (1.0 + cv)
        
        return min(1.0, regularity)