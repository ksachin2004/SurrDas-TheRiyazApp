"""
Sa-Relative Mapping & Calibration Stage

Fifth stage of the audio processing pipeline. Converts absolute frequencies
to Sa-relative cents representation for musical analysis.
"""

import numpy as np
from typing import Dict, Any, List, Optional
import logging

from ..exceptions import SaCalibrationError

logger = logging.getLogger(__name__)


class SaRelativeMappingStage:
    """
    Sa-relative mapping and calibration stage.
    
    Responsibilities:
    - Determine reference Sa frequency (manual or automatic)
    - Convert absolute frequencies to Sa-relative cents
    - Handle reference drift over long sessions
    - Validate Sa calibration quality
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Sa estimation parameters
        self.auto_sa_min_stability_duration = config.get('auto_sa_min_stability_duration', 1.0)  # seconds
        self.auto_sa_max_deviation_cents = config.get('auto_sa_max_deviation_cents', 20)
        self.sa_drift_threshold_cents = config.get('sa_drift_threshold_cents', 20)
        
        # Validation parameters
        self.min_sa_frequency = config.get('min_sa_frequency', 80)   # Hz
        self.max_sa_frequency = config.get('max_sa_frequency', 400)  # Hz
        
    def process(self, consensus_pitch: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process Sa-relative mapping and calibration.
        
        Args:
            consensus_pitch: Post-processed pitch data
            context: Processing context (may contain reference_sa_hz)
            
        Returns:
            Dictionary containing Sa-relative pitch data
            
        Raises:
            SaCalibrationError: If Sa calibration fails
        """
        logger.info("Starting Sa-relative mapping and calibration")
        
        try:
            frames = consensus_pitch['consensus_frames']
            
            if not frames:
                raise SaCalibrationError("No pitch frames available for Sa mapping")
            
            # Determine reference Sa frequency
            reference_sa_hz = self._determine_reference_sa(frames, context)
            
            # Convert frequencies to Sa-relative cents
            sa_relative_frames = self._convert_to_sa_relative_cents(frames, reference_sa_hz)
            
            # Detect and handle Sa drift
            drift_analysis = self._analyze_sa_drift(sa_relative_frames, reference_sa_hz)
            
            # Apply drift correction if necessary
            if drift_analysis['drift_detected']:
                sa_relative_frames = self._apply_drift_correction(sa_relative_frames, drift_analysis)
            
            # Validate Sa calibration quality
            calibration_quality = self._validate_sa_calibration(sa_relative_frames, reference_sa_hz)
            
            # Prepare output
            output = {
                'sa_relative_frames': sa_relative_frames,
                'reference_sa_hz': reference_sa_hz,
                'drift_analysis': drift_analysis,
                'calibration_quality': calibration_quality,
                'processing_metadata': {
                    'sa_determination_method': context.get('sa_determination_method', 'auto'),
                    'drift_correction_applied': drift_analysis['drift_detected'],
                    'parameters': self._get_processing_parameters()
                }
            }
            
            self._log_sa_mapping_results(output)
            
            return output
            
        except Exception as e:
            logger.error(f"Sa-relative mapping failed: {e}")
            raise SaCalibrationError(f"Sa-relative mapping failed: {e}") from e
    
    def _determine_reference_sa(self, frames: List[Dict[str, Any]], context: Dict[str, Any]) -> float:
        """
        Determine the reference Sa frequency.
        
        Args:
            frames: Pitch frames
            context: Processing context
            
        Returns:
            Reference Sa frequency in Hz
        """
        # Check if manual Sa is provided
        manual_sa = context.get('reference_sa_hz')
        
        if manual_sa is not None:
            # Validate manual Sa
            if self.min_sa_frequency <= manual_sa <= self.max_sa_frequency:
                logger.info(f"Using manual reference Sa: {manual_sa:.1f} Hz")
                context['sa_determination_method'] = 'manual'
                return float(manual_sa)
            else:
                logger.warning(f"Manual Sa {manual_sa:.1f} Hz outside valid range, using automatic estimation")
        
        # Automatic Sa estimation
        estimated_sa = self._estimate_sa_automatically(frames)
        context['sa_determination_method'] = 'automatic'
        
        logger.info(f"Estimated reference Sa: {estimated_sa:.1f} Hz")
        
        return estimated_sa
    
    def _estimate_sa_automatically(self, frames: List[Dict[str, Any]]) -> float:
        """
        Automatically estimate Sa frequency from pitch data.
        
        Args:
            frames: Pitch frames
            
        Returns:
            Estimated Sa frequency in Hz
        """
        # Extract confident voiced frequencies
        confident_frequencies = []
        
        for frame in frames:
            freq = frame['consensus_frequency']
            conf = frame['consensus_confidence']
            
            if freq > 0 and conf > 0.5:  # Only use confident estimates
                confident_frequencies.append(freq)
        
        if not confident_frequencies:
            # Fallback to a reasonable default
            logger.warning("No confident frequencies found, using default Sa = 220 Hz")
            return 220.0
        
        confident_frequencies = np.array(confident_frequencies)
        
        # Find stable pitch regions
        stable_pitches = self._find_stable_pitch_regions(confident_frequencies)
        
        if not stable_pitches:
            # Use most common frequency as fallback
            hist, bin_edges = np.histogram(confident_frequencies, bins=50)
            most_common_idx = np.argmax(hist)
            estimated_sa = (bin_edges[most_common_idx] + bin_edges[most_common_idx + 1]) / 2
            logger.info(f"Using most common frequency as Sa estimate: {estimated_sa:.1f} Hz")
            return estimated_sa
        
        # Use the most stable pitch as Sa estimate
        # In Indian classical music, Sa is often the most stable reference point
        stability_scores = [region['stability_score'] for region in stable_pitches]
        most_stable_idx = np.argmax(stability_scores)
        estimated_sa = stable_pitches[most_stable_idx]['mean_frequency']
        
        logger.debug(f"Found {len(stable_pitches)} stable regions, selected Sa = {estimated_sa:.1f} Hz")
        
        return estimated_sa
    
    def _find_stable_pitch_regions(self, frequencies: np.ndarray) -> List[Dict[str, Any]]:
        """
        Find stable pitch regions that could represent sustained notes.
        
        Args:
            frequencies: Array of frequencies
            
        Returns:
            List of stable pitch regions with statistics
        """
        if len(frequencies) < 10:
            return []
        
        # Create histogram to find pitch clusters
        hist, bin_edges = np.histogram(frequencies, bins=100)
        bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
        
        # Find peaks in histogram (potential stable pitches)
        from scipy.signal import find_peaks
        peaks, properties = find_peaks(hist, height=len(frequencies) * 0.01, distance=5)
        
        stable_regions = []
        
        for peak_idx in peaks:
            center_freq = bin_centers[peak_idx]
            peak_height = hist[peak_idx]
            
            # Find frequencies near this peak
            tolerance_hz = center_freq * 0.02  # 2% tolerance
            near_peak_mask = np.abs(frequencies - center_freq) <= tolerance_hz
            near_peak_freqs = frequencies[near_peak_mask]
            
            if len(near_peak_freqs) < 5:  # Need minimum samples
                continue
            
            # Calculate stability metrics
            mean_freq = np.mean(near_peak_freqs)
            std_freq = np.std(near_peak_freqs)
            stability_score = peak_height / (1 + std_freq)  # Higher is more stable
            
            stable_regions.append({
                'mean_frequency': mean_freq,
                'std_frequency': std_freq,
                'sample_count': len(near_peak_freqs),
                'stability_score': stability_score,
                'frequency_range': (np.min(near_peak_freqs), np.max(near_peak_freqs))
            })
        
        # Sort by stability score
        stable_regions.sort(key=lambda x: x['stability_score'], reverse=True)
        
        return stable_regions
    
    def _convert_to_sa_relative_cents(self, frames: List[Dict[str, Any]], reference_sa_hz: float) -> List[Dict[str, Any]]:
        """
        Convert absolute frequencies to Sa-relative cents.
        
        Args:
            frames: Pitch frames with absolute frequencies
            reference_sa_hz: Reference Sa frequency
            
        Returns:
            List of frames with Sa-relative cents
        """
        sa_relative_frames = []
        
        for frame in frames:
            sa_frame = frame.copy()
            
            freq = frame['consensus_frequency']
            
            if freq > 0 and reference_sa_hz > 0:
                # Convert to cents relative to Sa
                sa_relative_cents = 1200 * np.log2(freq / reference_sa_hz)
                sa_frame['sa_relative_cents'] = sa_relative_cents
            else:
                sa_frame['sa_relative_cents'] = 0.0  # Unvoiced
            
            sa_relative_frames.append(sa_frame)
        
        logger.debug(f"Converted {len(sa_relative_frames)} frames to Sa-relative cents")
        
        return sa_relative_frames
    
    def _analyze_sa_drift(self, sa_relative_frames: List[Dict[str, Any]], reference_sa_hz: float) -> Dict[str, Any]:
        """
        Analyze potential Sa reference drift over time.
        
        Args:
            sa_relative_frames: Frames with Sa-relative cents
            reference_sa_hz: Original reference Sa
            
        Returns:
            Dictionary containing drift analysis results
        """
        if len(sa_relative_frames) < 100:  # Need sufficient data
            return {
                'drift_detected': False,
                'drift_rate_cents_per_minute': 0.0,
                'total_drift_cents': 0.0,
                'confidence': 0.0
            }
        
        # Extract stable pitch regions over time
        frame_duration = 0.023  # Approximate frame duration in seconds
        
        # Divide recording into segments for drift analysis
        segment_duration = 30.0  # 30-second segments
        frames_per_segment = int(segment_duration / frame_duration)
        
        segment_sa_estimates = []
        segment_times = []
        
        for i in range(0, len(sa_relative_frames), frames_per_segment):
            segment_frames = sa_relative_frames[i:i + frames_per_segment]
            segment_time = i * frame_duration / 60.0  # Convert to minutes
            
            # Find most stable pitch in this segment (likely Sa)
            segment_cents = [f['sa_relative_cents'] for f in segment_frames 
                           if f['sa_relative_cents'] != 0 and f['consensus_confidence'] > 0.5]
            
            if len(segment_cents) > 10:
                # Find the most common pitch (histogram peak)
                hist, bin_edges = np.histogram(segment_cents, bins=50, range=(-1200, 1200))
                peak_idx = np.argmax(hist)
                estimated_sa_cents = (bin_edges[peak_idx] + bin_edges[peak_idx + 1]) / 2
                
                segment_sa_estimates.append(estimated_sa_cents)
                segment_times.append(segment_time)
        
        if len(segment_sa_estimates) < 3:
            return {
                'drift_detected': False,
                'drift_rate_cents_per_minute': 0.0,
                'total_drift_cents': 0.0,
                'confidence': 0.0
            }
        
        # Fit linear trend to Sa estimates over time
        segment_sa_estimates = np.array(segment_sa_estimates)
        segment_times = np.array(segment_times)
        
        # Linear regression
        coeffs = np.polyfit(segment_times, segment_sa_estimates, 1)
        drift_rate_cents_per_minute = coeffs[0]
        
        # Calculate total drift
        total_time_minutes = segment_times[-1] - segment_times[0]
        total_drift_cents = drift_rate_cents_per_minute * total_time_minutes
        
        # Assess confidence in drift detection
        predicted_sa = np.polyval(coeffs, segment_times)
        residuals = segment_sa_estimates - predicted_sa
        r_squared = 1 - (np.sum(residuals**2) / np.sum((segment_sa_estimates - np.mean(segment_sa_estimates))**2))
        
        drift_detected = (abs(total_drift_cents) > self.sa_drift_threshold_cents and r_squared > 0.5)
        
        return {
            'drift_detected': drift_detected,
            'drift_rate_cents_per_minute': drift_rate_cents_per_minute,
            'total_drift_cents': total_drift_cents,
            'confidence': r_squared,
            'segment_count': len(segment_sa_estimates),
            'analysis_duration_minutes': total_time_minutes
        }
    
    def _apply_drift_correction(self, sa_relative_frames: List[Dict[str, Any]], 
                               drift_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Apply drift correction to Sa-relative cents.
        
        Args:
            sa_relative_frames: Original Sa-relative frames
            drift_analysis: Drift analysis results
            
        Returns:
            Drift-corrected frames
        """
        corrected_frames = []
        frame_duration = 0.023  # Approximate frame duration
        drift_rate = drift_analysis['drift_rate_cents_per_minute']
        
        for i, frame in enumerate(sa_relative_frames):
            corrected_frame = frame.copy()
            
            # Calculate time-based correction
            time_minutes = i * frame_duration / 60.0
            drift_correction = drift_rate * time_minutes
            
            # Apply correction
            if frame['sa_relative_cents'] != 0:
                corrected_frame['sa_relative_cents'] = frame['sa_relative_cents'] - drift_correction
                corrected_frame['drift_correction_applied'] = drift_correction
            else:
                corrected_frame['drift_correction_applied'] = 0.0
            
            corrected_frames.append(corrected_frame)
        
        logger.info(f"Applied drift correction: {drift_rate:.2f} cents/minute")
        
        return corrected_frames
    
    def _validate_sa_calibration(self, sa_relative_frames: List[Dict[str, Any]], 
                                reference_sa_hz: float) -> Dict[str, Any]:
        """
        Validate the quality of Sa calibration.
        
        Args:
            sa_relative_frames: Sa-relative frames
            reference_sa_hz: Reference Sa frequency
            
        Returns:
            Dictionary containing calibration quality metrics
        """
        # Extract Sa-relative cents for analysis
        sa_cents = [f['sa_relative_cents'] for f in sa_relative_frames 
                   if f['sa_relative_cents'] != 0 and f['consensus_confidence'] > 0.5]
        
        if not sa_cents:
            return {
                'quality_score': 0.0,
                'sa_frequency_valid': False,
                'pitch_distribution_reasonable': False,
                'recommendations': ['No reliable pitch data for validation']
            }
        
        sa_cents = np.array(sa_cents)
        
        # Check if Sa frequency is in reasonable range
        sa_frequency_valid = self.min_sa_frequency <= reference_sa_hz <= self.max_sa_frequency
        
        # Check if pitch distribution is reasonable for vocal music
        pitch_range_cents = np.max(sa_cents) - np.min(sa_cents)
        pitch_distribution_reasonable = 200 <= pitch_range_cents <= 2400  # ~2 semitones to 2 octaves
        
        # Check if there's a reasonable amount of pitch content near Sa (0 cents)
        near_sa_mask = np.abs(sa_cents) <= 50  # Within 50 cents of Sa
        near_sa_percentage = np.sum(near_sa_mask) / len(sa_cents) * 100
        
        # Calculate overall quality score
        quality_factors = []
        
        if sa_frequency_valid:
            quality_factors.append(0.3)
        
        if pitch_distribution_reasonable:
            quality_factors.append(0.3)
        
        if near_sa_percentage > 5:  # At least 5% near Sa
            quality_factors.append(0.2)
        
        # Penalize extreme pitch values
        extreme_pitch_mask = np.abs(sa_cents) > 1200  # More than 1 octave from Sa
        extreme_percentage = np.sum(extreme_pitch_mask) / len(sa_cents) * 100
        
        if extreme_percentage < 10:  # Less than 10% extreme values
            quality_factors.append(0.2)
        
        quality_score = sum(quality_factors)
        
        # Generate recommendations
        recommendations = []
        
        if not sa_frequency_valid:
            recommendations.append(f"Sa frequency {reference_sa_hz:.1f} Hz may be outside typical vocal range")
        
        if not pitch_distribution_reasonable:
            recommendations.append(f"Pitch range {pitch_range_cents:.0f} cents may be unusual for vocal music")
        
        if near_sa_percentage < 5:
            recommendations.append("Very little pitch content near Sa - check Sa calibration")
        
        if extreme_percentage > 20:
            recommendations.append("High percentage of extreme pitch values - check for octave errors")
        
        return {
            'quality_score': quality_score,
            'sa_frequency_valid': sa_frequency_valid,
            'pitch_distribution_reasonable': pitch_distribution_reasonable,
            'near_sa_percentage': near_sa_percentage,
            'extreme_pitch_percentage': extreme_percentage,
            'pitch_range_cents': pitch_range_cents,
            'recommendations': recommendations
        }
    
    def _get_processing_parameters(self) -> Dict[str, Any]:
        """Get current processing parameters for metadata."""
        return {
            'auto_sa_min_stability_duration': self.auto_sa_min_stability_duration,
            'auto_sa_max_deviation_cents': self.auto_sa_max_deviation_cents,
            'sa_drift_threshold_cents': self.sa_drift_threshold_cents,
            'min_sa_frequency': self.min_sa_frequency,
            'max_sa_frequency': self.max_sa_frequency
        }
    
    def _log_sa_mapping_results(self, output: Dict[str, Any]) -> None:
        """Log Sa mapping results for monitoring."""
        
        reference_sa = output['reference_sa_hz']
        drift_analysis = output['drift_analysis']
        calibration_quality = output['calibration_quality']
        
        logger.info("Sa-relative mapping completed:")
        logger.info(f"  Reference Sa: {reference_sa:.1f} Hz")
        logger.info(f"  Determination method: {output['processing_metadata']['sa_determination_method']}")
        logger.info(f"  Calibration quality: {calibration_quality['quality_score']:.2f}")
        
        if drift_analysis['drift_detected']:
            logger.info(f"  Drift detected: {drift_analysis['drift_rate_cents_per_minute']:.2f} cents/min")
            logger.info(f"  Total drift: {drift_analysis['total_drift_cents']:.1f} cents")
        else:
            logger.info("  No significant drift detected")
        
        if calibration_quality['recommendations']:
            logger.warning(f"  Recommendations: {calibration_quality['recommendations']}")