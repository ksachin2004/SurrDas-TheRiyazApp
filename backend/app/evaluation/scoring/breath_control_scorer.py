"""
Breath Control & Endurance Scorer

Evaluates breath management, phrase length consistency, and sustain quality.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any

from .base import BaseScorer, ScoreComponent
from ...audio.processing.features import RecordingLevelFeatures, SegmentLevelFeatures

logger = logging.getLogger(__name__)


class BreathControlScorer(BaseScorer):
    """
    Evaluates breath control and endurance based on phrase patterns,
    sustain quality, and breath placement.
    """
    
    def __init__(self):
        super().__init__("BreathControlScorer", "1.0.0")
    
    def compute_score(self, data: Dict[str, Any]) -> ScoreComponent:
        """
        Compute breath control score.
        
        Args:
            data: Dictionary containing:
                - features: RecordingLevelFeatures
                - segments: List of SegmentLevelFeatures
                - breath_analysis: Dict with breath-related analysis
                - silence_segments: List of detected silence periods
        
        Returns:
            ScoreComponent with breath control evaluation
        """
        features = data['features']
        segments = data.get('segments', [])
        breath_analysis = data.get('breath_analysis', {})
        silence_segments = data.get('silence_segments', [])
        
        # Analyze phrase length consistency
        phrase_consistency = self._analyze_phrase_consistency(breath_analysis, features)
        
        # Analyze sustain quality
        sustain_quality = self._analyze_sustain_quality(segments)
        
        # Analyze breath placement appropriateness
        breath_placement = self._analyze_breath_placement(silence_segments, segments)
        
        # Analyze endurance (performance maintenance over time)
        endurance_score = self._analyze_endurance(segments, features)
        
        # Combine breath control metrics
        overall_score = (
            phrase_consistency * 0.3 +
            sustain_quality * 0.3 +
            breath_placement * 0.2 +
            endurance_score * 0.2
        )
        
        # Calculate confidence
        confidence = self._calculate_breath_confidence(segments, breath_analysis)
        
        metadata = {
            'phrase_consistency': phrase_consistency,
            'sustain_quality': sustain_quality,
            'breath_placement': breath_placement,
            'endurance_score': endurance_score,
            'average_phrase_length': features.average_phrase_length,
            'breath_frequency': features.breath_frequency,
            'sustain_quality_score': features.sustain_quality_score
        }
        
        return ScoreComponent(
            name="breath_control",
            value=self._validate_score(overall_score),
            confidence=self._validate_confidence(confidence),
            weight=0.15,
            metadata=metadata
        )
    
    def _analyze_phrase_consistency(self, breath_analysis: Dict[str, Any], features: RecordingLevelFeatures) -> float:
        """Analyze consistency of phrase lengths."""
        phrase_lengths = breath_analysis.get('phrase_lengths', [])
        
        if len(phrase_lengths) < 3:
            return 0.5  # Need at least 3 phrases for consistency analysis
        
        # Calculate coefficient of variation (lower is better for consistency)
        mean_length = np.mean(phrase_lengths)
        std_length = np.std(phrase_lengths)
        
        if mean_length == 0:
            return 0.0
        
        coefficient_of_variation = std_length / mean_length
        
        # Convert to consistency score (0 = very inconsistent, 1 = very consistent)
        consistency_score = max(0.0, 1.0 - coefficient_of_variation)
        
        # Bonus for appropriate average phrase length (8-15 seconds is good)
        length_appropriateness = self._evaluate_phrase_length_appropriateness(mean_length)
        
        return (consistency_score * 0.7 + length_appropriateness * 0.3)
    
    def _analyze_sustain_quality(self, segments: List[SegmentLevelFeatures]) -> float:
        """Analyze quality of sustained notes."""
        sustained_segments = [s for s in segments if s.segment_type.value == 'sustained_note']
        
        if not sustained_segments:
            return 0.5  # No sustained notes to analyze
        
        quality_scores = []
        for segment in sustained_segments:
            # Evaluate stability during sustain
            stability_score = max(0.0, 1.0 - segment.pitch_std_cents / 30.0)  # 30 cents = poor stability
            
            # Evaluate duration appropriateness
            duration_score = self._evaluate_sustain_duration(segment.duration)
            
            # Evaluate confidence maintenance
            confidence_score = segment.average_confidence
            
            # Combine factors
            quality = (stability_score * 0.4 + duration_score * 0.3 + confidence_score * 0.3)
            quality_scores.append(quality)
        
        return np.mean(quality_scores)
    
    def _analyze_breath_placement(self, silence_segments: List[Dict[str, Any]], segments: List[SegmentLevelFeatures]) -> float:
        """Analyze appropriateness of breath break placement."""
        if not silence_segments or not segments:
            return 0.5
        
        placement_scores = []
        
        for silence in silence_segments:
            # Check if silence occurs at musically appropriate boundaries
            # (e.g., end of phrases, between ornaments)
            
            silence_start = silence.get('start_time', 0)
            silence_end = silence.get('end_time', 0)
            
            # Find segments around this silence
            preceding_segments = [s for s in segments if s.end_time <= silence_start]
            following_segments = [s for s in segments if s.start_time >= silence_end]
            
            if preceding_segments and following_segments:
                # Check if this is a natural phrase boundary
                last_segment = preceding_segments[-1]
                next_segment = following_segments[0]
                
                # Good placement: after sustained notes or at end of ornaments
                if (last_segment.segment_type.value in ['sustained_note', 'meend', 'gamak'] and
                    next_segment.segment_type.value in ['sustained_note']):
                    placement_scores.append(1.0)  # Good placement
                else:
                    placement_scores.append(0.7)  # Acceptable placement
            else:
                placement_scores.append(0.5)  # Neutral (beginning/end of session)
        
        return np.mean(placement_scores) if placement_scores else 0.5
    
    def _analyze_endurance(self, segments: List[SegmentLevelFeatures], features: RecordingLevelFeatures) -> float:
        """Analyze maintenance of performance quality over session duration."""
        if len(segments) < 10:  # Need sufficient segments for trend analysis
            return 0.5
        
        # Divide session into quarters and compare quality
        total_duration = features.total_duration
        quarter_duration = total_duration / 4
        
        quarter_qualities = []
        for i in range(4):
            quarter_start = i * quarter_duration
            quarter_end = (i + 1) * quarter_duration
            
            quarter_segments = [s for s in segments 
                              if quarter_start <= s.start_time < quarter_end]
            
            if quarter_segments:
                # Average quality metrics for this quarter
                avg_confidence = np.mean([s.average_confidence for s in quarter_segments])
                avg_stability = np.mean([max(0.0, 1.0 - s.pitch_std_cents / 30.0) for s in quarter_segments])
                
                quarter_quality = (avg_confidence + avg_stability) / 2.0
                quarter_qualities.append(quarter_quality)
        
        if len(quarter_qualities) < 2:
            return 0.5
        
        # Calculate trend (negative slope indicates fatigue)
        time_points = list(range(len(quarter_qualities)))
        if len(time_points) > 1:
            slope = np.polyfit(time_points, quarter_qualities, 1)[0]
            
            # Convert slope to endurance score
            # Positive slope (improvement) = good endurance
            # Zero slope (maintenance) = good endurance  
            # Negative slope (decline) = poor endurance
            if slope >= 0:
                endurance_score = 1.0
            else:
                # Penalize decline, but not too harshly (some fatigue is natural)
                endurance_score = max(0.3, 1.0 + slope * 2.0)  # slope is negative
        else:
            endurance_score = 0.5
        
        return endurance_score
    
    def _evaluate_phrase_length_appropriateness(self, mean_length: float) -> float:
        """Evaluate appropriateness of average phrase length."""
        # Optimal phrase length for Indian classical music: 8-15 seconds
        if 8.0 <= mean_length <= 15.0:
            return 1.0
        elif 5.0 <= mean_length < 8.0:
            return 0.7 + 0.3 * (mean_length - 5.0) / 3.0  # Gradually increase
        elif 15.0 < mean_length <= 20.0:
            return 1.0 - 0.3 * (mean_length - 15.0) / 5.0  # Gradually decrease
        elif mean_length < 5.0:
            return max(0.0, mean_length / 5.0)  # Too short
        else:
            return max(0.0, 1.0 - (mean_length - 20.0) / 20.0)  # Too long
    
    def _evaluate_sustain_duration(self, duration: float) -> float:
        """Evaluate appropriateness of sustain duration."""
        # Good sustain duration: 2-8 seconds
        if 2.0 <= duration <= 8.0:
            return 1.0
        elif 1.0 <= duration < 2.0:
            return 0.5 + 0.5 * (duration - 1.0)  # Short but acceptable
        elif 8.0 < duration <= 12.0:
            return 1.0 - 0.3 * (duration - 8.0) / 4.0  # Long but manageable
        elif duration < 1.0:
            return max(0.0, duration)  # Too short
        else:
            return max(0.0, 1.0 - (duration - 12.0) / 12.0)  # Too long
    
    def _calculate_breath_confidence(self, segments: List[SegmentLevelFeatures], breath_analysis: Dict[str, Any]) -> float:
        """Calculate confidence in breath control analysis."""
        if not segments:
            return 0.0
        
        # Base confidence on data completeness and analysis depth
        avg_completeness = np.mean([s.data_completeness for s in segments])
        
        # Factor in number of phrases analyzed
        phrase_count = len(breath_analysis.get('phrase_lengths', []))
        phrase_factor = min(1.0, phrase_count / 5.0)  # Full confidence with 5+ phrases
        
        # Factor in session duration (longer sessions provide more data)
        duration_factor = min(1.0, len(segments) / 20.0)  # Full confidence with 20+ segments
        
        return avg_completeness * phrase_factor * duration_factor
    
    def get_scorer_info(self) -> Dict[str, Any]:
        """Get scorer information."""
        return {
            'name': self.name,
            'version': self.version,
            'description': 'Evaluates breath control, phrase consistency, and endurance',
            'weight': 0.15,
            'evaluation_criteria': [
                'Phrase length consistency',
                'Sustain quality and duration',
                'Breath placement appropriateness',
                'Performance endurance over session'
            ],
            'optimal_ranges': {
                'phrase_length_seconds': (8.0, 15.0),
                'sustain_duration_seconds': (2.0, 8.0),
                'consistency_coefficient': (0.0, 0.3)
            }
        }