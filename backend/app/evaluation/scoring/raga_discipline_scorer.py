"""
Raga Discipline Scorer

Evaluates adherence to raga-specific rules, swara usage patterns,
and traditional musical constraints.
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any

from .base import BaseScorer, ScoreComponent
from .data_structures import RagaProfile
from ...audio.processing.features import RecordingLevelFeatures

logger = logging.getLogger(__name__)


class RagaDisciplineScorer(BaseScorer):
    """
    Evaluates adherence to raga-specific musical rules and traditions.
    """
    
    def __init__(self):
        super().__init__("RagaDisciplineScorer", "1.0.0")
    
    def compute_score(self, data: Dict[str, Any]) -> ScoreComponent:
        """
        Compute raga discipline score.
        
        Args:
            data: Dictionary containing:
                - features: RecordingLevelFeatures
                - raga_profile: RagaProfile with raga-specific rules
                - swara_usage: Dict with swara usage statistics
                - phrase_analysis: Dict with phrase pattern analysis
                - forbidden_combinations: List of detected forbidden patterns
        
        Returns:
            ScoreComponent with raga discipline evaluation
        """
        features = data['features']
        raga_profile = data.get('raga_profile')
        swara_usage = data.get('swara_usage', {})
        phrase_analysis = data.get('phrase_analysis', {})
        forbidden_combinations = data.get('forbidden_combinations', [])
        
        if not raga_profile:
            return ScoreComponent(
                name="raga_discipline",
                value=0.5,  # Neutral score without raga context
                confidence=0.2,
                weight=0.15,
                metadata={'note': 'No raga context provided for evaluation'}
            )
        
        # Evaluate different aspects of raga discipline
        swara_adherence = self._evaluate_swara_adherence(swara_usage, raga_profile)
        vadi_samvadi_emphasis = self._evaluate_vadi_samvadi_emphasis(swara_usage, raga_profile)
        forbidden_usage_penalty = self._evaluate_forbidden_usage(forbidden_combinations, raga_profile)
        phrase_appropriateness = self._evaluate_phrase_appropriateness(phrase_analysis, raga_profile)
        
        # Combine discipline metrics
        overall_discipline = (
            swara_adherence * 0.3 +
            vadi_samvadi_emphasis * 0.3 +
            (1.0 - forbidden_usage_penalty) * 0.2 +  # Penalty becomes positive contribution
            phrase_appropriateness * 0.2
        )
        
        # Calculate confidence
        confidence = self._calculate_discipline_confidence(swara_usage, raga_profile)
        
        metadata = {
            'swara_adherence': swara_adherence,
            'vadi_samvadi_emphasis': vadi_samvadi_emphasis,
            'forbidden_usage_penalty': forbidden_usage_penalty,
            'phrase_appropriateness': phrase_appropriateness,
            'raga_name': raga_profile.name,
            'forbidden_violations': len(forbidden_combinations),
            'total_swara_detections': sum(swara_usage.values()) if swara_usage else 0
        }
        
        return ScoreComponent(
            name="raga_discipline",
            value=self._validate_score(overall_discipline),
            confidence=self._validate_confidence(confidence),
            weight=0.15,
            metadata=metadata
        )
    
    def _evaluate_swara_adherence(self, swara_usage: Dict[str, int], raga_profile: RagaProfile) -> float:
        """Evaluate adherence to raga's swara set."""
        if not swara_usage:
            return 0.5
        
        total_usage = sum(swara_usage.values())
        if total_usage == 0:
            return 0.5
        
        # Calculate usage of allowed vs forbidden swaras
        allowed_usage = 0
        forbidden_usage = 0
        
        # Combine aroha and avaroha swaras for allowed set
        allowed_swaras = set(raga_profile.aroha_swaras + raga_profile.avaroha_swaras)
        
        for swara, count in swara_usage.items():
            if swara in allowed_swaras:
                allowed_usage += count
            elif swara in raga_profile.varjya_swaras:
                forbidden_usage += count
            # Other swaras are neutral (not explicitly forbidden but not characteristic)
        
        # Calculate adherence score
        adherence_ratio = allowed_usage / total_usage
        forbidden_penalty = forbidden_usage / total_usage
        
        # Strong penalty for forbidden swaras
        adherence_score = adherence_ratio - (forbidden_penalty * 2.0)
        
        return max(0.0, min(1.0, adherence_score))
    
    def _evaluate_vadi_samvadi_emphasis(self, swara_usage: Dict[str, int], raga_profile: RagaProfile) -> float:
        """Evaluate appropriate emphasis on vadi and samvadi."""
        if not swara_usage:
            return 0.5
        
        total_usage = sum(swara_usage.values())
        if total_usage == 0:
            return 0.5
        
        # Calculate actual emphasis ratios
        vadi_usage = swara_usage.get(raga_profile.vadi, 0) / total_usage
        samvadi_usage = swara_usage.get(raga_profile.samvadi, 0) / total_usage
        
        # Expected emphasis ratios (based on traditional practice)
        expected_vadi_ratio = 0.25  # Vadi should comprise ~25% of total time
        expected_samvadi_ratio = 0.15  # Samvadi should comprise ~15% of total time
        
        # Calculate emphasis scores
        vadi_score = 1.0 - abs(vadi_usage - expected_vadi_ratio) / expected_vadi_ratio
        samvadi_score = 1.0 - abs(samvadi_usage - expected_samvadi_ratio) / expected_samvadi_ratio
        
        # Combine with vadi getting higher weight
        emphasis_score = (vadi_score * 0.6 + samvadi_score * 0.4)
        
        return max(0.0, emphasis_score)
    
    def _evaluate_forbidden_usage(self, forbidden_combinations: List[Dict[str, Any]], raga_profile: RagaProfile) -> float:
        """Evaluate penalty for using forbidden swara combinations."""
        if not forbidden_combinations:
            return 0.0  # No violations = no penalty
        
        # Calculate penalty based on severity and frequency of violations
        total_penalty = 0.0
        
        for violation in forbidden_combinations:
            severity = violation.get('severity', 'medium')
            duration = violation.get('duration', 0.0)
            confidence = violation.get('confidence', 1.0)
            
            # Severity-based penalty
            if severity == 'high':
                base_penalty = 0.3
            elif severity == 'medium':
                base_penalty = 0.2
            else:  # low
                base_penalty = 0.1
            
            # Duration-weighted penalty (longer violations are worse)
            duration_factor = min(1.0, duration / 2.0)  # Cap at 2 seconds
            
            # Confidence-weighted penalty
            violation_penalty = base_penalty * duration_factor * confidence
            total_penalty += violation_penalty
        
        # Cap total penalty at 1.0
        return min(1.0, total_penalty)
    
    def _evaluate_phrase_appropriateness(self, phrase_analysis: Dict[str, Any], raga_profile: RagaProfile) -> float:
        """Evaluate appropriateness of phrase patterns for the raga."""
        if not phrase_analysis:
            return 0.5
        
        detected_phrases = phrase_analysis.get('characteristic_phrases', [])
        if not detected_phrases:
            return 0.5
        
        # Check how many detected phrases match raga's characteristic patterns
        matching_phrases = 0
        total_phrases = len(detected_phrases)
        
        for phrase in detected_phrases:
            phrase_pattern = phrase.get('pattern', '')
            confidence = phrase.get('confidence', 0.0)
            
            # Check if this pattern matches any characteristic phrase of the raga
            if self._matches_characteristic_pattern(phrase_pattern, raga_profile.characteristic_phrases):
                matching_phrases += confidence  # Weight by confidence
        
        if total_phrases == 0:
            return 0.5
        
        appropriateness_score = matching_phrases / total_phrases
        return min(1.0, appropriateness_score)
    
    def _matches_characteristic_pattern(self, detected_pattern: str, characteristic_patterns: List[str]) -> bool:
        """Check if detected pattern matches any characteristic pattern."""
        # Simple pattern matching - in practice, this would use more sophisticated
        # musical pattern matching algorithms
        
        for char_pattern in characteristic_patterns:
            # Simple substring matching for now
            if char_pattern.lower() in detected_pattern.lower():
                return True
        
        return False
    
    def _calculate_discipline_confidence(self, swara_usage: Dict[str, int], raga_profile: RagaProfile) -> float:
        """Calculate confidence in raga discipline analysis."""
        if not swara_usage:
            return 0.0
        
        total_detections = sum(swara_usage.values())
        
        # Base confidence on number of swara detections
        detection_factor = min(1.0, total_detections / 50.0)  # Full confidence with 50+ detections
        
        # Factor in coverage of raga's swara set
        allowed_swaras = set(raga_profile.aroha_swaras + raga_profile.avaroha_swaras)
        detected_swaras = set(swara_usage.keys())
        coverage = len(detected_swaras.intersection(allowed_swaras)) / len(allowed_swaras)
        
        return detection_factor * coverage
    
    def get_scorer_info(self) -> Dict[str, Any]:
        """Get scorer information."""
        return {
            'name': self.name,
            'version': self.version,
            'description': 'Evaluates adherence to raga-specific rules and traditions',
            'weight': 0.15,
            'evaluation_criteria': [
                'Swara set adherence (aroha/avaroha)',
                'Vadi/samvadi emphasis appropriateness',
                'Avoidance of forbidden swara combinations',
                'Characteristic phrase pattern usage'
            ],
            'expected_emphasis': {
                'vadi_ratio': 0.25,
                'samvadi_ratio': 0.15
            },
            'violation_penalties': {
                'high_severity': 0.3,
                'medium_severity': 0.2,
                'low_severity': 0.1
            }
        }