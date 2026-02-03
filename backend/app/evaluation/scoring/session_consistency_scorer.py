"""
Session Consistency Scorer

Evaluates consistency of performance quality throughout a practice session.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any

from .base import BaseScorer, ScoreComponent
from ...audio.processing.features import RecordingLevelFeatures, SegmentLevelFeatures

logger = logging.getLogger(__name__)


class SessionConsistencyScorer(BaseScorer):
    """
    Evaluates consistency of performance quality across a practice session.
    """
    
    def __init__(self):
        super().__init__("SessionConsistencyScorer", "1.0.0")
    
    def compute_score(self, data: Dict[str, Any]) -> ScoreComponent:
        """
        Compute session consistency score.
        
        Args:
            data: Dictionary containing:
                - features: RecordingLevelFeatures
                - segments: List of SegmentLevelFeatures
                - temporal_analysis: Dict with time-based analysis
                - quality_metrics: List of quality metrics over time
        
        Returns:
            ScoreComponent with session consistency evaluation
        """
        features = data['features']
        segments = data.get('segments', [])
        temporal_analysis = data.get('temporal_analysis', {})
        quality_metrics = data.get('quality_metrics', [])
        
        if len(segments) < 10:  # Need sufficient data for consistency analysis
            return ScoreComponent(
                name="session_consistency",
                value=0.5,
                confidence=0.3,
                weight=0.10,
                metadata={'note': 'Insufficient segments for consistency analysis'}
            )
        
        # Evaluate different aspects of consistency
        pitch_consistency = self._evaluate_pitch_consistency(segments)
        quality_consistency = self._evaluate_quality_consistency(quality_metrics)
        temporal_stability = self._evaluate_temporal_stability(temporal_analysis)
        fatigue_resistance = self._evaluate_fatigue_resistance(segments, features)
        
        # Combine consistency metrics
        overall_consistency = (
            pitch_consistency * 0.3 +
            quality_consistency * 0.3 +
            temporal_stability * 0.2 +
            fatigue_resistance * 0.2
        )
        
        # Calculate confidence
        confidence = self._calculate_consistency_confidence(segments, quality_metrics)
        
        metadata = {
            'pitch_consistency': pitch_consistency,
            'quality_consistency': quality_consistency,
            'temporal_stability': temporal_stability,
            'fatigue_resistance': fatigue_resistance,
            'segments_analyzed': len(segments),
            'session_duration': features.total_duration
        }
        
        return ScoreComponent(
            name="session_consistency",
            value=self._validate_score(overall_consistency),
            confidence=self._validate_confidence(confidence),
            weight=0.10,
            metadata=metadata
        )
    
    def _evaluate_pitch_consistency(self, segments: List[SegmentLevelFeatures]) -> float:
        """Evaluate consistency of pitch accuracy across segments."""
        # Calculate pitch accuracy for each segment
        accuracy_scores = []
        
        for segment in segments:
            if segment.average_confidence > 0.3:  # Only consider reliable segments
                # Convert pitch standard deviation to accuracy score
                accuracy = max(0.0, 1.0 - segment.pitch_std_cents / 30.0)  # 30 cents = poor accuracy
                accuracy_scores.append(accuracy)
        
        if len(accuracy_scores) < 3:
            return 0.5
        
        # Calculate consistency as inverse of coefficient of variation
        mean_accuracy = np.mean(accuracy_scores)
        std_accuracy = np.std(accuracy_scores)
        
        if mean_accuracy == 0:
            return 0.0
        
        coefficient_of_variation = std_accuracy / mean_accuracy
        consistency_score = max(0.0, 1.0 - coefficient_of_variation)
        
        return consistency_score
    
    def _evaluate_quality_consistency(self, quality_metrics: List[float]) -> float:
        """Evaluate consistency of overall quality metrics."""
        if len(quality_metrics) < 5:
            return 0.5
        
        # Calculate consistency of quality over time
        mean_quality = np.mean(quality_metrics)
        std_quality = np.std(quality_metrics)
        
        if mean_quality == 0:
            return 0.0
        
        # Lower coefficient of variation indicates better consistency
        coefficient_of_variation = std_quality / mean_quality
        consistency_score = max(0.0, 1.0 - coefficient_of_variation)
        
        return consistency_score
    
    def _evaluate_temporal_stability(self, temporal_analysis: Dict[str, Any]) -> float:
        """Evaluate stability of performance over time."""
        time_segments = temporal_analysis.get('time_segments', [])
        
        if len(time_segments) < 4:  # Need at least 4 time segments
            return 0.5
        
        # Analyze trend in performance over time
        segment_qualities = [seg.get('quality_score', 0.5) for seg in time_segments]
        
        # Calculate linear trend
        time_points = list(range(len(segment_qualities)))
        if len(time_points) > 1:
            slope, intercept = np.polyfit(time_points, segment_qualities, 1)
            
            # Stability score based on slope magnitude
            # Small slope (either direction) indicates stability
            stability_score = max(0.0, 1.0 - abs(slope) * 5.0)  # Scale factor for slope
        else:
            stability_score = 0.5
        
        # Also consider variance across time segments
        variance_score = max(0.0, 1.0 - np.var(segment_qualities) * 2.0)  # Scale factor for variance
        
        # Combine trend stability and variance stability
        temporal_stability = (stability_score * 0.6 + variance_score * 0.4)
        
        return temporal_stability
    
    def _evaluate_fatigue_resistance(self, segments: List[SegmentLevelFeatures], features: RecordingLevelFeatures) -> float:
        """Evaluate resistance to fatigue over the session."""
        if features.total_duration < 600:  # Less than 10 minutes - fatigue not a major factor
            return 0.8  # Give benefit of doubt for short sessions
        
        # Divide session into thirds and compare performance
        total_duration = features.total_duration
        third_duration = total_duration / 3
        
        first_third = [s for s in segments if s.start_time < third_duration]
        last_third = [s for s in segments if s.start_time >= 2 * third_duration]
        
        if not first_third or not last_third:
            return 0.5
        
        # Calculate average quality for first and last thirds
        first_quality = np.mean([s.average_confidence for s in first_third])
        last_quality = np.mean([s.average_confidence for s in last_third])
        
        # Fatigue resistance based on quality maintenance
        if first_quality == 0:
            return 0.5
        
        quality_ratio = last_quality / first_quality
        
        # Score based on how well quality is maintained
        if quality_ratio >= 0.9:  # Maintained 90% or better
            fatigue_resistance = 1.0
        elif quality_ratio >= 0.8:  # Maintained 80-90%
            fatigue_resistance = 0.8
        elif quality_ratio >= 0.7:  # Maintained 70-80%
            fatigue_resistance = 0.6
        else:  # Below 70% maintenance
            fatigue_resistance = max(0.0, quality_ratio)
        
        return fatigue_resistance
    
    def _calculate_consistency_confidence(self, segments: List[SegmentLevelFeatures], quality_metrics: List[float]) -> float:
        """Calculate confidence in consistency analysis."""
        # Base confidence on amount of data available
        segment_factor = min(1.0, len(segments) / 20.0)  # Full confidence with 20+ segments
        quality_factor = min(1.0, len(quality_metrics) / 10.0)  # Full confidence with 10+ quality points
        
        # Factor in average confidence of segments
        if segments:
            avg_segment_confidence = np.mean([s.average_confidence for s in segments])
        else:
            avg_segment_confidence = 0.0
        
        return segment_factor * quality_factor * avg_segment_confidence
    
    def get_scorer_info(self) -> Dict[str, Any]:
        """Get scorer information."""
        return {
            'name': self.name,
            'version': self.version,
            'description': 'Evaluates consistency of performance throughout session',
            'weight': 0.10,
            'evaluation_criteria': [
                'Pitch accuracy consistency across segments',
                'Overall quality metric consistency',
                'Temporal stability (minimal trend)',
                'Fatigue resistance (quality maintenance)'
            ],
            'minimum_requirements': {
                'min_segments': 10,
                'min_quality_points': 5,
                'min_duration_for_fatigue_analysis': 600  # seconds
            }
        }