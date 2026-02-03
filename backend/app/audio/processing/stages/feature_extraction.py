"""
Musical Feature Extraction Stage

Sixth stage of the audio processing pipeline. Extracts musical features
including ornaments, breath control, and performance characteristics.
"""

import numpy as np
from typing import Dict, Any, List, Optional
import logging

from ..features import SegmentLevelFeatures, SegmentType, MeendSegment, GamakSegment, BreathAnalysis
from ..exceptions import FeatureExtractionError

logger = logging.getLogger(__name__)


class FeatureExtractionStage:
    """
    Musical feature extraction stage.
    
    Responsibilities:
    - Detect and analyze meend (glide) ornaments
    - Detect and analyze gamak (oscillatory) ornaments
    - Analyze breath control and phrase patterns
    - Extract pitch stability and deviation metrics
    - Segment audio into musical units
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sample_rate = config['target_sample_rate']
        self.hop_length = config['hop_length']
        self.frame_duration = self.hop_length / self.sample_rate
        
        # Meend detection parameters
        self.meend_min_duration = config.get('meend_min_duration', 0.2)
        self.meend_min_range = config.get('meend_min_range', 100)  # cents
        self.meend_smoothness_threshold = config.get('meend_smoothness_threshold', 0.8)
        
        # Gamak detection parameters
        self.gamak_min_cycles = config.get('gamak_min_cycles', 2)
        self.gamak_freq_range = config.get('gamak_freq_range', (2, 8))  # Hz
        self.gamak_min_amplitude = config.get('gamak_min_amplitude', 20)  # cents
        
        # Segmentation parameters
        self.min_segment_duration = config.get('min_segment_duration', 0.1)
        self.stability_threshold_cents = config.get('stability_threshold_cents', 30)
        
    def process(self, sa_relative_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process musical feature extraction.
        
        Args:
            sa_relative_data: Sa-relative pitch data
            context: Processing context
            
        Returns:
            Dictionary containing extracted musical features
            
        Raises:
            FeatureExtractionError: If feature extraction fails
        """
        logger.info("Starting musical feature extraction")
        
        try:
            sa_relative_frames = sa_relative_data['sa_relative_frames']
            
            if not sa_relative_frames:
                raise FeatureExtractionError("No Sa-relative frames available for feature extraction")
            
            # Extract pitch contour for analysis
            pitch_contour = self._extract_pitch_contour(sa_relative_frames)
            
            # Segment audio into musical units
            segments = self._segment_audio(sa_relative_frames, pitch_contour)
            
            # Detect meend ornaments
            meend_segments = self._detect_meend_ornaments(sa_relative_frames, pitch_contour)
            
            # Detect gamak ornaments
            gamak_segments = self._detect_gamak_ornaments(sa_relative_frames, pitch_contour)
            
            # Analyze breath control patterns
            breath_analysis = self._analyze_breath_control(sa_relative_frames, segments)
            
            # Extract pitch stability metrics
            stability_metrics = self._extract_stability_metrics(sa_relative_frames, pitch_contour)
            
            # Prepare output
            output = {
                'segments': [seg.to_dict() for seg in segments],
                'ornaments': {
                    'meend_segments': [meend.to_dict() for meend in meend_segments],
                    'gamak_segments': [gamak.to_dict() for gamak in gamak_segments]
                },
                'breath_analysis': breath_analysis.to_dict() if breath_analysis else {},
                'stability_metrics': stability_metrics,
                'pitch_contour': pitch_contour,
                'processing_metadata': {
                    'total_segments': len(segments),
                    'meend_count': len(meend_segments),
                    'gamak_count': len(gamak_segments),
                    'parameters': self._get_processing_parameters()
                }
            }
            
            self._log_feature_extraction_results(output)
            
            return output
            
        except Exception as e:
            logger.error(f"Musical feature extraction failed: {e}")
            raise FeatureExtractionError(f"Musical feature extraction failed: {e}") from e
    
    def _extract_pitch_contour(self, sa_relative_frames: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Extract clean pitch contour for analysis.
        
        Args:
            sa_relative_frames: Sa-relative frames
            
        Returns:
            Dictionary containing pitch contour data
        """
        timestamps = []
        cents = []
        confidences = []
        voiced_mask = []
        
        for i, frame in enumerate(sa_relative_frames):
            timestamp = i * self.frame_duration
            sa_cents = frame['sa_relative_cents']
            confidence = frame['consensus_confidence']
            
            timestamps.append(timestamp)
            cents.append(sa_cents)
            confidences.append(confidence)
            voiced_mask.append(sa_cents != 0 and confidence > 0.3)
        
        return {
            'timestamps': np.array(timestamps),
            'cents': np.array(cents),
            'confidences': np.array(confidences),
            'voiced_mask': np.array(voiced_mask),
            'duration': timestamps[-1] if timestamps else 0.0
        }
    
    def _segment_audio(self, sa_relative_frames: List[Dict[str, Any]], 
                      pitch_contour: Dict[str, Any]) -> List[SegmentLevelFeatures]:
        """
        Segment audio into musical units.
        
        Args:
            sa_relative_frames: Sa-relative frames
            pitch_contour: Pitch contour data
            
        Returns:
            List of segment features
        """
        segments = []
        
        timestamps = pitch_contour['timestamps']
        cents = pitch_contour['cents']
        confidences = pitch_contour['confidences']
        voiced_mask = pitch_contour['voiced_mask']
        
        if not np.any(voiced_mask):
            return segments
        
        # Find voiced regions
        voiced_regions = self._find_voiced_regions(voiced_mask, timestamps)
        
        for start_idx, end_idx in voiced_regions:
            if end_idx - start_idx < int(self.min_segment_duration / self.frame_duration):
                continue
            
            # Extract segment data
            segment_cents = cents[start_idx:end_idx]
            segment_confs = confidences[start_idx:end_idx]
            segment_voiced = voiced_mask[start_idx:end_idx]
            
            # Filter to only voiced frames
            voiced_cents = segment_cents[segment_voiced]
            voiced_confs = segment_confs[segment_voiced]
            
            if len(voiced_cents) < 3:
                continue
            
            # Classify segment type
            segment_type = self._classify_segment_type(voiced_cents)
            
            # Calculate segment statistics
            start_time = timestamps[start_idx]
            end_time = timestamps[end_idx - 1]
            duration = end_time - start_time
            
            mean_pitch = np.mean(voiced_cents)
            pitch_std = np.std(voiced_cents)
            pitch_range = np.max(voiced_cents) - np.min(voiced_cents)
            
            # Calculate pitch drift rate
            if len(voiced_cents) > 1:
                time_points = np.linspace(0, duration, len(voiced_cents))
                drift_coeffs = np.polyfit(time_points, voiced_cents, 1)
                pitch_drift_rate = drift_coeffs[0]  # cents per second
            else:
                pitch_drift_rate = 0.0
            
            # Create segment
            segment = SegmentLevelFeatures(
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                segment_type=segment_type,
                primary_swara=self._estimate_primary_swara(mean_pitch),
                swara_stability=self._calculate_swara_stability(voiced_cents),
                mean_pitch_cents=mean_pitch,
                pitch_std_cents=pitch_std,
                pitch_range_cents=pitch_range,
                pitch_drift_rate=pitch_drift_rate,
                average_confidence=np.mean(voiced_confs),
                data_completeness=np.sum(segment_voiced) / len(segment_voiced),
                frame_indices=list(range(start_idx, end_idx)),
                confidence_scores=segment_confs.tolist()
            )
            
            segments.append(segment)
        
        logger.debug(f"Created {len(segments)} audio segments")
        
        return segments
    
    def _find_voiced_regions(self, voiced_mask: np.ndarray, timestamps: np.ndarray) -> List[tuple]:
        """Find continuous voiced regions in the audio."""
        regions = []
        in_voiced_region = False
        region_start = 0
        
        for i, is_voiced in enumerate(voiced_mask):
            if is_voiced and not in_voiced_region:
                region_start = i
                in_voiced_region = True
            elif not is_voiced and in_voiced_region:
                regions.append((region_start, i))
                in_voiced_region = False
        
        # Handle case where audio ends in voiced region
        if in_voiced_region:
            regions.append((region_start, len(voiced_mask)))
        
        return regions
    
    def _classify_segment_type(self, cents: np.ndarray) -> SegmentType:
        """
        Classify the type of musical segment.
        
        Args:
            cents: Pitch values in cents
            
        Returns:
            Segment type classification
        """
        if len(cents) < 3:
            return SegmentType.UNCERTAIN
        
        pitch_std = np.std(cents)
        pitch_range = np.max(cents) - np.min(cents)
        
        # Simple classification heuristics
        if pitch_std < self.stability_threshold_cents and pitch_range < 50:
            return SegmentType.SUSTAINED_NOTE
        elif pitch_range > 200:  # Large pitch movement
            # Check if it's a smooth glide (meend) or oscillatory (gamak)
            if self._is_smooth_glide(cents):
                return SegmentType.MEEND
            elif self._has_oscillatory_pattern(cents):
                return SegmentType.GAMAK
            else:
                return SegmentType.UNCERTAIN
        else:
            return SegmentType.UNCERTAIN
    
    def _is_smooth_glide(self, cents: np.ndarray) -> bool:
        """Check if pitch pattern represents a smooth glide."""
        if len(cents) < 5:
            return False
        
        # Fit linear trend
        x = np.arange(len(cents))
        coeffs = np.polyfit(x, cents, 1)
        predicted = np.polyval(coeffs, x)
        
        # Calculate R-squared
        ss_res = np.sum((cents - predicted) ** 2)
        ss_tot = np.sum((cents - np.mean(cents)) ** 2)
        
        if ss_tot == 0:
            return False
        
        r_squared = 1 - (ss_res / ss_tot)
        
        return r_squared > self.meend_smoothness_threshold
    
    def _has_oscillatory_pattern(self, cents: np.ndarray) -> bool:
        """Check if pitch pattern has oscillatory characteristics."""
        if len(cents) < 10:
            return False
        
        # Simple oscillation detection using zero crossings of detrended signal
        detrended = cents - np.mean(cents)
        zero_crossings = np.sum(np.diff(np.sign(detrended)) != 0)
        
        # Estimate oscillation rate
        duration = len(cents) * self.frame_duration
        oscillation_rate = zero_crossings / (2 * duration)  # Hz
        
        return (self.gamak_freq_range[0] <= oscillation_rate <= self.gamak_freq_range[1] and
                np.std(cents) > self.gamak_min_amplitude)
    
    def _detect_meend_ornaments(self, sa_relative_frames: List[Dict[str, Any]], 
                               pitch_contour: Dict[str, Any]) -> List[MeendSegment]:
        """
        Detect meend (glide) ornaments.
        
        Args:
            sa_relative_frames: Sa-relative frames
            pitch_contour: Pitch contour data
            
        Returns:
            List of detected meend segments
        """
        meend_segments = []
        
        timestamps = pitch_contour['timestamps']
        cents = pitch_contour['cents']
        voiced_mask = pitch_contour['voiced_mask']
        
        # Find continuous voiced segments
        voiced_regions = self._find_voiced_regions(voiced_mask, timestamps)
        
        for start_idx, end_idx in voiced_regions:
            segment_duration = timestamps[end_idx - 1] - timestamps[start_idx]
            
            if segment_duration < self.meend_min_duration:
                continue
            
            segment_cents = cents[start_idx:end_idx]
            segment_voiced = voiced_mask[start_idx:end_idx]
            
            # Only analyze voiced portions
            voiced_cents = segment_cents[segment_voiced]
            
            if len(voiced_cents) < 5:
                continue
            
            # Check for smooth glide characteristics
            if not self._is_smooth_glide(voiced_cents):
                continue
            
            # Check pitch range
            pitch_range = np.max(voiced_cents) - np.min(voiced_cents)
            if pitch_range < self.meend_min_range:
                continue
            
            # Calculate meend characteristics
            start_time = timestamps[start_idx]
            end_time = timestamps[end_idx - 1]
            start_pitch = voiced_cents[0]
            end_pitch = voiced_cents[-1]
            
            # Calculate smoothness (R-squared of linear fit)
            x = np.arange(len(voiced_cents))
            coeffs = np.polyfit(x, voiced_cents, 1)
            predicted = np.polyval(coeffs, x)
            
            ss_res = np.sum((voiced_cents - predicted) ** 2)
            ss_tot = np.sum((voiced_cents - np.mean(voiced_cents)) ** 2)
            smoothness = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
            
            # Calculate glide rate
            rate = (end_pitch - start_pitch) / segment_duration  # cents per second
            
            meend = MeendSegment(
                start_time=start_time,
                end_time=end_time,
                start_pitch=start_pitch,
                end_pitch=end_pitch,
                smoothness=smoothness,
                rate=rate,
                duration=segment_duration
            )
            
            meend_segments.append(meend)
        
        logger.debug(f"Detected {len(meend_segments)} meend ornaments")
        
        return meend_segments
    
    def _detect_gamak_ornaments(self, sa_relative_frames: List[Dict[str, Any]], 
                               pitch_contour: Dict[str, Any]) -> List[GamakSegment]:
        """
        Detect gamak (oscillatory) ornaments.
        
        Args:
            sa_relative_frames: Sa-relative frames
            pitch_contour: Pitch contour data
            
        Returns:
            List of detected gamak segments
        """
        gamak_segments = []
        
        timestamps = pitch_contour['timestamps']
        cents = pitch_contour['cents']
        voiced_mask = pitch_contour['voiced_mask']
        
        # Find continuous voiced segments
        voiced_regions = self._find_voiced_regions(voiced_mask, timestamps)
        
        for start_idx, end_idx in voiced_regions:
            segment_cents = cents[start_idx:end_idx]
            segment_voiced = voiced_mask[start_idx:end_idx]
            
            # Only analyze voiced portions
            voiced_cents = segment_cents[segment_voiced]
            
            if len(voiced_cents) < 10:  # Need sufficient data for oscillation analysis
                continue
            
            # Check for oscillatory pattern
            if not self._has_oscillatory_pattern(voiced_cents):
                continue
            
            # Calculate oscillation characteristics
            start_time = timestamps[start_idx]
            end_time = timestamps[end_idx - 1]
            duration = end_time - start_time
            center_pitch = np.mean(voiced_cents)
            amplitude = np.std(voiced_cents) * 2  # Approximate peak-to-peak
            
            # Estimate oscillation rate using autocorrelation
            oscillation_rate = self._estimate_oscillation_rate(voiced_cents)
            
            # Calculate regularity (consistency of oscillation)
            regularity = self._calculate_oscillation_regularity(voiced_cents, oscillation_rate)
            
            # Check minimum criteria
            if (duration < 0.5 or  # Minimum duration
                amplitude < self.gamak_min_amplitude or  # Minimum amplitude
                not (self.gamak_freq_range[0] <= oscillation_rate <= self.gamak_freq_range[1])):
                continue
            
            gamak = GamakSegment(
                start_time=start_time,
                end_time=end_time,
                center_pitch=center_pitch,
                oscillation_rate=oscillation_rate,
                amplitude=amplitude,
                regularity=regularity,
                duration=duration
            )
            
            gamak_segments.append(gamak)
        
        logger.debug(f"Detected {len(gamak_segments)} gamak ornaments")
        
        return gamak_segments
    
    def _estimate_oscillation_rate(self, cents: np.ndarray) -> float:
        """Estimate oscillation rate using autocorrelation."""
        if len(cents) < 10:
            return 0.0
        
        # Remove DC component
        detrended = cents - np.mean(cents)
        
        # Compute autocorrelation
        autocorr = np.correlate(detrended, detrended, mode='full')
        autocorr = autocorr[len(autocorr)//2:]
        
        # Normalize
        if autocorr[0] > 0:
            autocorr = autocorr / autocorr[0]
        else:
            return 0.0
        
        # Find first significant peak (excluding zero lag)
        min_period_samples = int(1.0 / (self.gamak_freq_range[1] * self.frame_duration))
        max_period_samples = int(1.0 / (self.gamak_freq_range[0] * self.frame_duration))
        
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
    
    def _calculate_oscillation_regularity(self, cents: np.ndarray, oscillation_rate: float) -> float:
        """Calculate regularity of oscillation pattern."""
        if oscillation_rate <= 0 or len(cents) < 10:
            return 0.0
        
        # Expected period in samples
        expected_period = 1.0 / (oscillation_rate * self.frame_duration)
        
        # Find zero crossings of detrended signal
        detrended = cents - np.mean(cents)
        zero_crossings = []
        
        for i in range(1, len(detrended)):
            if detrended[i-1] * detrended[i] < 0:  # Sign change
                zero_crossings.append(i)
        
        if len(zero_crossings) < 4:  # Need at least 2 complete cycles
            return 0.0
        
        # Calculate periods between zero crossings
        periods = []
        for i in range(2, len(zero_crossings), 2):  # Every other crossing (complete cycles)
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
        regularity = 1.0 / (1.0 + cv)  # Higher regularity for lower variation
        
        return min(1.0, regularity)
    
    def _analyze_breath_control(self, sa_relative_frames: List[Dict[str, Any]], 
                               segments: List[SegmentLevelFeatures]) -> Optional[BreathAnalysis]:
        """
        Analyze breath control and phrase patterns.
        
        Args:
            sa_relative_frames: Sa-relative frames
            segments: Audio segments
            
        Returns:
            Breath analysis results or None if insufficient data
        """
        if not segments:
            return None
        
        # Extract phrase boundaries (gaps between segments)
        breath_markers = []
        phrase_lengths = []
        
        for i in range(len(segments) - 1):
            current_end = segments[i].end_time
            next_start = segments[i + 1].start_time
            gap_duration = next_start - current_end
            
            # Consider gaps > 0.2s as breath breaks
            if gap_duration > 0.2:
                breath_markers.append(current_end + gap_duration / 2)
                phrase_lengths.append(segments[i].duration)
        
        # Add the last segment duration
        if segments:
            phrase_lengths.append(segments[-1].duration)
        
        if not phrase_lengths:
            return None
        
        # Calculate breath control metrics
        average_phrase_length = np.mean(phrase_lengths)
        phrase_length_std = np.std(phrase_lengths)
        phrase_length_consistency = 1.0 / (1.0 + phrase_length_std / average_phrase_length) if average_phrase_length > 0 else 0
        longest_phrase = np.max(phrase_lengths)
        
        # Calculate breath frequency (breaths per minute)
        total_duration = sa_relative_frames[-1]['frame_index'] * self.frame_duration if sa_relative_frames else 0
        breath_frequency = len(breath_markers) / (total_duration / 60) if total_duration > 0 else 0
        
        # Calculate sustain quality score (based on phrase length consistency and average length)
        sustain_quality_score = (phrase_length_consistency + min(1.0, average_phrase_length / 10.0)) / 2
        
        # Placeholder fatigue indicators
        fatigue_indicators = {
            'phrase_length_decline': 0.0,  # Would need session-level analysis
            'pitch_stability_decline': 0.0,
            'breath_frequency_increase': 0.0
        }
        
        return BreathAnalysis(
            breath_markers=breath_markers,
            phrase_lengths=phrase_lengths,
            average_phrase_length=average_phrase_length,
            phrase_length_consistency=phrase_length_consistency,
            longest_phrase=longest_phrase,
            breath_frequency=breath_frequency,
            sustain_quality_score=sustain_quality_score,
            fatigue_indicators=fatigue_indicators
        )
    
    def _extract_stability_metrics(self, sa_relative_frames: List[Dict[str, Any]], 
                                  pitch_contour: Dict[str, Any]) -> Dict[str, Any]:
        """Extract pitch stability and deviation metrics."""
        
        cents = pitch_contour['cents']
        voiced_mask = pitch_contour['voiced_mask']
        confidences = pitch_contour['confidences']
        
        voiced_cents = cents[voiced_mask]
        voiced_confidences = confidences[voiced_mask]
        
        if len(voiced_cents) == 0:
            return {
                'overall_stability': 0.0,
                'pitch_deviation_std': 0.0,
                'stable_regions_count': 0,
                'average_confidence': 0.0
            }
        
        # Calculate overall pitch stability
        overall_stability = 1.0 / (1.0 + np.std(voiced_cents) / 100.0)  # Normalize by 100 cents
        
        # Calculate pitch deviation standard deviation
        pitch_deviation_std = np.std(voiced_cents)
        
        # Count stable regions (regions with low pitch variation)
        stable_regions_count = self._count_stable_regions(voiced_cents)
        
        # Average confidence
        average_confidence = np.mean(voiced_confidences)
        
        return {
            'overall_stability': overall_stability,
            'pitch_deviation_std': pitch_deviation_std,
            'stable_regions_count': stable_regions_count,
            'average_confidence': average_confidence,
            'voiced_frames_percentage': np.sum(voiced_mask) / len(voiced_mask) * 100
        }
    
    def _count_stable_regions(self, cents: np.ndarray) -> int:
        """Count regions with stable pitch (low variation)."""
        if len(cents) < 10:
            return 0
        
        # Use sliding window to find stable regions
        window_size = int(1.0 / self.frame_duration)  # 1-second windows
        stable_count = 0
        
        for i in range(0, len(cents) - window_size, window_size // 2):
            window = cents[i:i + window_size]
            if np.std(window) < self.stability_threshold_cents:
                stable_count += 1
        
        return stable_count
    
    def _estimate_primary_swara(self, cents: float) -> Optional[str]:
        """Estimate primary swara from cents value."""
        # Simplified swara mapping (would be more sophisticated in full implementation)
        swara_positions = {
            'Sa': 0, 'Re': 200, 'Ga': 400, 'Ma': 500, 
            'Pa': 700, 'Dha': 900, 'Ni': 1100
        }
        
        # Find closest swara
        min_distance = float('inf')
        closest_swara = None
        
        for swara, position in swara_positions.items():
            distance = abs(cents - position)
            if distance < min_distance:
                min_distance = distance
                closest_swara = swara
        
        # Only return if reasonably close (within 100 cents)
        return closest_swara if min_distance < 100 else None
    
    def _calculate_swara_stability(self, cents: np.ndarray) -> float:
        """Calculate stability of swara (how consistently it's maintained)."""
        if len(cents) < 3:
            return 0.0
        
        # Calculate coefficient of variation
        mean_cents = np.mean(cents)
        std_cents = np.std(cents)
        
        if mean_cents == 0:
            return 0.0
        
        cv = std_cents / abs(mean_cents)
        stability = 1.0 / (1.0 + cv)
        
        return min(1.0, stability)
    
    def _get_processing_parameters(self) -> Dict[str, Any]:
        """Get current processing parameters for metadata."""
        return {
            'meend_min_duration': self.meend_min_duration,
            'meend_min_range': self.meend_min_range,
            'meend_smoothness_threshold': self.meend_smoothness_threshold,
            'gamak_min_cycles': self.gamak_min_cycles,
            'gamak_freq_range': self.gamak_freq_range,
            'gamak_min_amplitude': self.gamak_min_amplitude,
            'min_segment_duration': self.min_segment_duration,
            'stability_threshold_cents': self.stability_threshold_cents
        }
    
    def _log_feature_extraction_results(self, output: Dict[str, Any]) -> None:
        """Log feature extraction results for monitoring."""
        
        metadata = output['processing_metadata']
        
        logger.info("Musical feature extraction completed:")
        logger.info(f"  Total segments: {metadata['total_segments']}")
        logger.info(f"  Meend ornaments: {metadata['meend_count']}")
        logger.info(f"  Gamak ornaments: {metadata['gamak_count']}")
        
        if output['breath_analysis']:
            breath = output['breath_analysis']
            logger.info(f"  Average phrase length: {breath.get('average_phrase_length', 0):.1f}s")
            logger.info(f"  Breath frequency: {breath.get('breath_frequency', 0):.1f}/min")
        
        stability = output['stability_metrics']
        logger.info(f"  Overall stability: {stability.get('overall_stability', 0):.2f}")
        logger.info(f"  Voiced content: {stability.get('voiced_frames_percentage', 0):.1f}%")