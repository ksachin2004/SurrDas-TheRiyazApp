"""
Dimensional Evaluator

Implements the six-dimensional scoring framework for Indian classical music practice:
1. Swar Shuddhata (Intonation Accuracy) - 25% weight
2. Pitch Stability & Control - 20% weight  
3. Meend & Gamak Quality - 15% weight
4. Breath Control & Endurance - 15% weight
5. Raga Discipline - 15% weight
6. Session Consistency - 10% weight
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from .base import BaseScorer, ScoreComponent, ScoreAggregator, ScoreResult
from .breath_control_scorer import BreathControlScorer
from .raga_discipline_scorer import RagaDisciplineScorer
from .session_consistency_scorer import SessionConsistencyScorer
from .data_structures import RagaProfile, PersonalBaseline
from ...audio.processing.features import RecordingLevelFeatures, SegmentLevelFeatures

logger = logging.getLogger(__name__)


@dataclass
class RagaProfile:
    """Raga-specific information for contextual evaluation."""
    name: str
    aroha_swaras: List[str]
    avaroha_swaras: List[str]
    vadi: str
    samvadi: str
    varjya_swaras: List[str]
    komal_swaras: List[str]
    tivra_swaras: List[str]
    typical_ornament_density: float
    characteristic_phrases: List[str]


@dataclass
class PersonalBaseline:
    """Personal baseline for normalized scoring."""
    average_pitch_accuracy: float
    pitch_stability_norm: float
    ornament_execution_baseline: float
    typical_session_length: float
    average_phrase_length: float
    breath_control_baseline: float
    day_to_day_variance: float
    baseline_confidence: float


@dataclass
class RagaProfile:
    """Raga-specific information for contextual evaluation."""
    name: str
    aroha_swaras: List[str]
    avaroha_swaras: List[str]
    vadi: str
    samvadi: str
    varjya_swaras: List[str]
    komal_swaras: List[str]
    tivra_swaras: List[str]
    typical_ornament_density: float
    characteristic_phrases: List[str]


@dataclass
class PersonalBaseline:
    """Personal baseline for normalized scoring."""
    average_pitch_accuracy: float
    pitch_stability_norm: float
    ornament_execution_baseline: float
    typical_session_length: float
    average_phrase_length: float
    breath_control_baseline: float
    day_to_day_variance: float
    baseline_confidence: float


class SwarShuddhataScorerr(BaseScorer):
    """
    Evaluates intonation accuracy within raga-specific expectations.
    Applies raga-specific tolerance bands and weights vadi/samvadi appropriately.
    """
    
    def __init__(self):
        super().__init__("SwarShuddhataScorer", "1.0.0")
        self.tolerance_bands = self._get_default_tolerance_bands()
    
    def compute_score(self, data: Dict[str, Any]) -> ScoreComponent:
        """
        Compute swar shuddhata score.
        
        Args:
            data: Dictionary containing:
                - features: RecordingLevelFeatures
                - raga_profile: RagaProfile
                - personal_baseline: PersonalBaseline
                - pitch_deviations: List of pitch deviations in cents
                - swara_detections: List of detected swaras
                - confidence_weights: List of confidence values
        
        Returns:
            ScoreComponent with swar shuddhata evaluation
        """
        features = data['features']
        raga_profile = data.get('raga_profile')
        pitch_deviations = data.get('pitch_deviations', [])
        swara_detections = data.get('swara_detections', [])
        confidence_weights = data.get('confidence_weights', [])
        
        if not pitch_deviations or not swara_detections:
            return ScoreComponent(
                name="swar_shuddhata",
                value=0.0,
                confidence=0.0,
                weight=0.25,
                metadata={'error': 'Insufficient pitch data'}
            )
        
        # Apply raga-specific tolerance bands
        tolerance_bands = self._get_raga_tolerance_bands(raga_profile)
        
        # Calculate weighted accuracy
        accuracy_scores = []
        swara_weights = []
        
        for deviation, swara, confidence in zip(pitch_deviations, swara_detections, confidence_weights):
            if confidence < 0.3:  # Skip low-confidence detections
                continue
                
            tolerance = tolerance_bands.get(swara, 20.0)  # Default 20 cents
            swara_weight = self._get_swara_importance_weight(swara, raga_profile)
            
            # Calculate accuracy score for this swara
            accuracy = max(0.0, 1.0 - abs(deviation) / (2 * tolerance))
            accuracy_scores.append(accuracy)
            swara_weights.append(swara_weight * confidence)
        
        if not accuracy_scores:
            return ScoreComponent(
                name="swar_shuddhata",
                value=0.0,
                confidence=0.0,
                weight=0.25,
                metadata={'error': 'No reliable pitch detections'}
            )
        
        # Compute weighted average accuracy
        total_weight = sum(swara_weights)
        if total_weight > 0:
            weighted_accuracy = sum(acc * weight for acc, weight in zip(accuracy_scores, swara_weights)) / total_weight
        else:
            weighted_accuracy = np.mean(accuracy_scores)
        
        # Calculate overall confidence
        overall_confidence = np.mean(confidence_weights) if confidence_weights else 0.0
        
        # Analyze vadi/samvadi performance
        vadi_accuracy = self._analyze_vadi_performance(pitch_deviations, swara_detections, raga_profile)
        samvadi_accuracy = self._analyze_samvadi_performance(pitch_deviations, swara_detections, raga_profile)
        
        metadata = {
            'weighted_accuracy': weighted_accuracy,
            'vadi_accuracy': vadi_accuracy,
            'samvadi_accuracy': samvadi_accuracy,
            'total_detections': len(accuracy_scores),
            'average_deviation_cents': np.mean([abs(d) for d in pitch_deviations]),
            'raga_context': raga_profile.name if raga_profile else 'unknown'
        }
        
        return ScoreComponent(
            name="swar_shuddhata",
            value=self._validate_score(weighted_accuracy),
            confidence=self._validate_confidence(overall_confidence),
            weight=0.25,
            metadata=metadata
        )
    
    def _get_raga_tolerance_bands(self, raga_profile: Optional[RagaProfile]) -> Dict[str, float]:
        """Get raga-specific tolerance bands for pitch accuracy."""
        if not raga_profile:
            return self.tolerance_bands
        
        # Raga-specific adjustments
        tolerance_bands = self.tolerance_bands.copy()
        
        # Komal swaras typically need tighter tolerance
        for swara in raga_profile.komal_swaras:
            tolerance_bands[swara] = tolerance_bands.get(swara, 20.0) * 0.75
        
        # Tivra swaras also need precision
        for swara in raga_profile.tivra_swaras:
            tolerance_bands[swara] = tolerance_bands.get(swara, 20.0) * 0.8
        
        # Vadi and samvadi need highest precision
        tolerance_bands[raga_profile.vadi] = tolerance_bands.get(raga_profile.vadi, 20.0) * 0.6
        tolerance_bands[raga_profile.samvadi] = tolerance_bands.get(raga_profile.samvadi, 20.0) * 0.7
        
        return tolerance_bands
    
    def _get_swara_importance_weight(self, swara: str, raga_profile: Optional[RagaProfile]) -> float:
        """Get importance weight for a swara in the given raga context."""
        if not raga_profile:
            return 1.0
        
        if swara == raga_profile.vadi:
            return 3.0  # Vadi gets highest weight
        elif swara == raga_profile.samvadi:
            return 2.0  # Samvadi gets second highest
        elif swara in raga_profile.varjya_swaras:
            return 0.1  # Forbidden swaras get penalty weight
        else:
            return 1.0  # Normal weight for other swaras
    
    def _analyze_vadi_performance(self, pitch_deviations: List[float], swara_detections: List[str], raga_profile: Optional[RagaProfile]) -> float:
        """Analyze accuracy specifically for the vadi (most important note)."""
        if not raga_profile:
            return 0.5
        
        vadi_deviations = [dev for dev, swara in zip(pitch_deviations, swara_detections) if swara == raga_profile.vadi]
        
        if not vadi_deviations:
            return 0.5  # No vadi detections
        
        avg_deviation = np.mean([abs(dev) for dev in vadi_deviations])
        tolerance = self.tolerance_bands.get(raga_profile.vadi, 20.0) * 0.6  # Tight tolerance for vadi
        
        return max(0.0, 1.0 - avg_deviation / (2 * tolerance))
    
    def _analyze_samvadi_performance(self, pitch_deviations: List[float], swara_detections: List[str], raga_profile: Optional[RagaProfile]) -> float:
        """Analyze accuracy specifically for the samvadi (second most important note)."""
        if not raga_profile:
            return 0.5
        
        samvadi_deviations = [dev for dev, swara in zip(pitch_deviations, swara_detections) if swara == raga_profile.samvadi]
        
        if not samvadi_deviations:
            return 0.5  # No samvadi detections
        
        avg_deviation = np.mean([abs(dev) for dev in samvadi_deviations])
        tolerance = self.tolerance_bands.get(raga_profile.samvadi, 20.0) * 0.7  # Tight tolerance for samvadi
        
        return max(0.0, 1.0 - avg_deviation / (2 * tolerance))
    
    def _get_default_tolerance_bands(self) -> Dict[str, float]:
        """Get default tolerance bands for swaras (in cents)."""
        return {
            'Sa': 8.0,   # Perfect consonance - very tight
            'Re': 15.0,  # Variable depending on raga
            'Ga': 15.0,  # Variable depending on raga
            'Ma': 12.0,  # Important for many ragas
            'Pa': 8.0,   # Perfect consonance - very tight
            'Dha': 15.0, # Variable depending on raga
            'Ni': 15.0,  # Variable depending on raga
            # Komal variants (will be adjusted by raga-specific logic)
            'Re_komal': 12.0,
            'Ga_komal': 12.0,
            'Dha_komal': 12.0,
            'Ni_komal': 12.0,
            # Tivra variants
            'Ma_tivra': 10.0
        }
    
    def get_scorer_info(self) -> Dict[str, Any]:
        """Get scorer information."""
        return {
            'name': self.name,
            'version': self.version,
            'description': 'Evaluates intonation accuracy with raga-specific context',
            'weight': 0.25,
            'tolerance_bands': self.tolerance_bands,
            'evaluation_criteria': [
                'Vadi accuracy (3x weight)',
                'Samvadi accuracy (2x weight)',
                'Komal/tivra swara precision',
                'Overall pitch deviation from expected values'
            ]
        }


class StabilityControlScorer(BaseScorer):
    """
    Evaluates pitch stability and control during sustained notes and ornaments.
    """
    
    def __init__(self):
        super().__init__("StabilityControlScorer", "1.0.0")
    
    def compute_score(self, data: Dict[str, Any]) -> ScoreComponent:
        """
        Compute pitch stability and control score.
        
        Args:
            data: Dictionary containing features and analysis data
        
        Returns:
            ScoreComponent with stability evaluation
        """
        features = data['features']
        segments = data.get('segments', [])
        
        if not segments:
            return ScoreComponent(
                name="stability_control",
                value=0.0,
                confidence=0.0,
                weight=0.20,
                metadata={'error': 'No segment data available'}
            )
        
        # Analyze sustained note stability
        sustained_stability = self._analyze_sustained_note_stability(segments)
        
        # Analyze transition smoothness
        transition_smoothness = self._analyze_transition_smoothness(segments)
        
        # Analyze ornament control
        ornament_control = self._analyze_ornament_control(segments)
        
        # Combine stability metrics
        overall_stability = (
            sustained_stability * 0.5 +
            transition_smoothness * 0.3 +
            ornament_control * 0.2
        )
        
        # Calculate confidence based on data quality
        confidence = self._calculate_stability_confidence(segments)
        
        metadata = {
            'sustained_note_stability': sustained_stability,
            'transition_smoothness': transition_smoothness,
            'ornament_control': ornament_control,
            'segments_analyzed': len(segments),
            'overall_stability': overall_stability
        }
        
        return ScoreComponent(
            name="stability_control",
            value=self._validate_score(overall_stability),
            confidence=self._validate_confidence(confidence),
            weight=0.20,
            metadata=metadata
        )
    
    def _analyze_sustained_note_stability(self, segments: List[SegmentLevelFeatures]) -> float:
        """Analyze stability during sustained notes."""
        sustained_segments = [s for s in segments if s.segment_type.value == 'sustained_note']
        
        if not sustained_segments:
            return 0.5  # No sustained notes to analyze
        
        stability_scores = []
        for segment in sustained_segments:
            # Lower standard deviation indicates better stability
            if segment.pitch_std_cents > 0:
                stability = max(0.0, 1.0 - segment.pitch_std_cents / 50.0)  # 50 cents = very unstable
                stability_scores.append(stability)
        
        return np.mean(stability_scores) if stability_scores else 0.5
    
    def _analyze_transition_smoothness(self, segments: List[SegmentLevelFeatures]) -> float:
        """Analyze smoothness of transitions between notes."""
        # Since we don't have explicit transition segments, analyze meend segments as transitions
        transition_segments = [s for s in segments if s.segment_type.value == 'meend']
        
        if not transition_segments:
            return 0.5  # No transitions to analyze
        
        smoothness_scores = []
        for segment in transition_segments:
            # Analyze pitch drift rate as indicator of smoothness
            if segment.pitch_drift_rate is not None:
                # Lower drift rate indicates smoother transition
                smoothness = max(0.0, 1.0 - abs(segment.pitch_drift_rate) / 100.0)  # 100 cents/sec = very rough
                smoothness_scores.append(smoothness)
        
        return np.mean(smoothness_scores) if smoothness_scores else 0.5
    
    def _analyze_ornament_control(self, segments: List[SegmentLevelFeatures]) -> float:
        """Analyze control during ornament execution."""
        ornament_segments = [s for s in segments if s.segment_type.value in ['meend', 'gamak', 'andolan']]
        
        if not ornament_segments:
            return 0.5  # No ornaments to analyze
        
        control_scores = []
        for segment in ornament_segments:
            # Combine stability and confidence for ornament control
            stability_factor = max(0.0, 1.0 - segment.pitch_std_cents / 30.0)  # Ornaments allow more variation
            confidence_factor = segment.average_confidence
            
            control_score = (stability_factor + confidence_factor) / 2.0
            control_scores.append(control_score)
        
        return np.mean(control_scores) if control_scores else 0.5
    
    def _calculate_stability_confidence(self, segments: List[SegmentLevelFeatures]) -> float:
        """Calculate confidence in stability analysis."""
        if not segments:
            return 0.0
        
        # Base confidence on data completeness and segment count
        avg_completeness = np.mean([s.data_completeness for s in segments])
        segment_count_factor = min(1.0, len(segments) / 10.0)  # Full confidence with 10+ segments
        
        return avg_completeness * segment_count_factor
    
    def get_scorer_info(self) -> Dict[str, Any]:
        """Get scorer information."""
        return {
            'name': self.name,
            'version': self.version,
            'description': 'Evaluates pitch stability and control',
            'weight': 0.20,
            'evaluation_criteria': [
                'Sustained note consistency',
                'Transition smoothness',
                'Ornament execution control',
                'Overall pitch stability'
            ]
        }


class OrnamentQualityScorer(BaseScorer):
    """
    Evaluates the quality and appropriateness of ornament execution.
    """
    
    def __init__(self):
        super().__init__("OrnamentQualityScorer", "1.0.0")
    
    def compute_score(self, data: Dict[str, Any]) -> ScoreComponent:
        """
        Compute ornament quality score.
        
        Args:
            data: Dictionary containing ornament analysis data
        
        Returns:
            ScoreComponent with ornament quality evaluation
        """
        features = data['features']
        raga_profile = data.get('raga_profile')
        ornament_data = data.get('ornament_data', {})
        
        if not ornament_data:
            return ScoreComponent(
                name="ornament_quality",
                value=0.5,  # Neutral score if no ornaments detected
                confidence=0.3,
                weight=0.15,
                metadata={'note': 'No ornaments detected for evaluation'}
            )
        
        # Evaluate different types of ornaments
        meend_quality = self._evaluate_meend_quality(ornament_data.get('meend_segments', []))
        gamak_quality = self._evaluate_gamak_quality(ornament_data.get('gamak_segments', []))
        ornament_appropriateness = self._evaluate_ornament_appropriateness(ornament_data, raga_profile)
        
        # Combine ornament quality metrics
        overall_quality = (
            meend_quality * 0.4 +
            gamak_quality * 0.4 +
            ornament_appropriateness * 0.2
        )
        
        # Calculate confidence
        confidence = self._calculate_ornament_confidence(ornament_data)
        
        metadata = {
            'meend_quality': meend_quality,
            'gamak_quality': gamak_quality,
            'ornament_appropriateness': ornament_appropriateness,
            'meend_count': len(ornament_data.get('meend_segments', [])),
            'gamak_count': len(ornament_data.get('gamak_segments', [])),
            'overall_quality': overall_quality
        }
        
        return ScoreComponent(
            name="ornament_quality",
            value=self._validate_score(overall_quality),
            confidence=self._validate_confidence(confidence),
            weight=0.15,
            metadata=metadata
        )
    
    def _evaluate_meend_quality(self, meend_segments: List[Dict[str, Any]]) -> float:
        """Evaluate quality of meend (glide) ornaments."""
        if not meend_segments:
            return 0.5  # Neutral if no meends
        
        quality_scores = []
        for meend in meend_segments:
            # Evaluate smoothness, duration appropriateness, and pitch range
            smoothness = meend.get('smoothness', 0.5)
            duration_score = self._evaluate_meend_duration(meend.get('duration', 0))
            range_score = self._evaluate_meend_range(meend.get('pitch_range_cents', 0))
            
            quality = (smoothness * 0.5 + duration_score * 0.3 + range_score * 0.2)
            quality_scores.append(quality)
        
        return np.mean(quality_scores)
    
    def _evaluate_gamak_quality(self, gamak_segments: List[Dict[str, Any]]) -> float:
        """Evaluate quality of gamak (oscillation) ornaments."""
        if not gamak_segments:
            return 0.5  # Neutral if no gamaks
        
        quality_scores = []
        for gamak in gamak_segments:
            # Evaluate regularity, rate appropriateness, and control
            regularity = gamak.get('regularity', 0.5)
            rate_score = self._evaluate_gamak_rate(gamak.get('oscillation_rate', 0))
            control_score = gamak.get('control_quality', 0.5)
            
            quality = (regularity * 0.4 + rate_score * 0.3 + control_score * 0.3)
            quality_scores.append(quality)
        
        return np.mean(quality_scores)
    
    def _evaluate_ornament_appropriateness(self, ornament_data: Dict[str, Any], raga_profile: Optional[RagaProfile]) -> float:
        """Evaluate appropriateness of ornament usage for the raga."""
        if not raga_profile:
            return 0.5  # Can't evaluate without raga context
        
        # Check ornament density against raga expectations
        total_ornaments = len(ornament_data.get('meend_segments', [])) + len(ornament_data.get('gamak_segments', []))
        session_duration = ornament_data.get('session_duration', 1.0)  # Avoid division by zero
        ornament_density = total_ornaments / (session_duration / 60.0)  # Per minute
        
        expected_density = raga_profile.typical_ornament_density
        density_score = max(0.0, 1.0 - abs(ornament_density - expected_density) / expected_density)
        
        return density_score
    
    def _evaluate_meend_duration(self, duration: float) -> float:
        """Evaluate appropriateness of meend duration."""
        # Typical meend should be 0.2-2.0 seconds
        if 0.2 <= duration <= 2.0:
            return 1.0
        elif duration < 0.2:
            return max(0.0, duration / 0.2)  # Too short
        else:
            return max(0.0, 1.0 - (duration - 2.0) / 3.0)  # Too long
    
    def _evaluate_meend_range(self, pitch_range_cents: float) -> float:
        """Evaluate appropriateness of meend pitch range."""
        # Typical meend should span 100-600 cents
        if 100 <= pitch_range_cents <= 600:
            return 1.0
        elif pitch_range_cents < 100:
            return max(0.0, pitch_range_cents / 100.0)  # Too narrow
        else:
            return max(0.0, 1.0 - (pitch_range_cents - 600) / 600.0)  # Too wide
    
    def _evaluate_gamak_rate(self, rate: float) -> float:
        """Evaluate appropriateness of gamak oscillation rate."""
        # Typical gamak should be 2-8 Hz
        if 2.0 <= rate <= 8.0:
            return 1.0
        elif rate < 2.0:
            return max(0.0, rate / 2.0)  # Too slow
        else:
            return max(0.0, 1.0 - (rate - 8.0) / 8.0)  # Too fast
    
    def _calculate_ornament_confidence(self, ornament_data: Dict[str, Any]) -> float:
        """Calculate confidence in ornament analysis."""
        total_ornaments = len(ornament_data.get('meend_segments', [])) + len(ornament_data.get('gamak_segments', []))
        
        if total_ornaments == 0:
            return 0.3  # Low confidence when no ornaments detected
        
        # Base confidence on number of ornaments analyzed
        count_factor = min(1.0, total_ornaments / 5.0)  # Full confidence with 5+ ornaments
        
        # Factor in average confidence of detections
        avg_detection_confidence = ornament_data.get('average_detection_confidence', 0.5)
        
        return count_factor * avg_detection_confidence
    
    def get_scorer_info(self) -> Dict[str, Any]:
        """Get scorer information."""
        return {
            'name': self.name,
            'version': self.version,
            'description': 'Evaluates ornament execution quality and appropriateness',
            'weight': 0.15,
            'evaluation_criteria': [
                'Meend smoothness and duration',
                'Gamak regularity and rate',
                'Ornament density appropriateness',
                'Musical context suitability'
            ]
        }


class DimensionalEvaluator:
    """
    Main evaluator that coordinates all dimensional scorers and produces
    comprehensive session evaluations.
    """
    
    def __init__(self):
        """Initialize dimensional evaluator with all scorers."""
        self.scorers = {
            'swar_shuddhata': SwarShuddhataScorerr(),
            'stability_control': StabilityControlScorer(),
            'ornament_quality': OrnamentQualityScorer(),
            'breath_control': BreathControlScorer(),
            'raga_discipline': RagaDisciplineScorer(),
            'session_consistency': SessionConsistencyScorer()
        }
        self.aggregator = ScoreAggregator()
    
    def evaluate_session(
        self,
        features: RecordingLevelFeatures,
        analysis_data: Dict[str, Any],
        raga_profile: Optional[RagaProfile] = None,
        personal_baseline: Optional[PersonalBaseline] = None
    ) -> ScoreResult:
        """
        Evaluate a complete practice session across all dimensions.
        
        Args:
            features: Recording-level features from audio processing
            analysis_data: Additional analysis data (segments, ornaments, etc.)
            raga_profile: Raga-specific context information
            personal_baseline: Personal baseline for normalization
        
        Returns:
            Complete score result with dimensional breakdown
        """
        logger.info(f"Evaluating session {features.recording_id} across {len(self.scorers)} dimensions")
        
        # Prepare data for scorers
        scorer_data = {
            'features': features,
            'raga_profile': raga_profile,
            'personal_baseline': personal_baseline,
            **analysis_data
        }
        
        # Compute scores for each dimension
        score_components = []
        for scorer_name, scorer in self.scorers.items():
            try:
                component = scorer.compute_score(scorer_data)
                score_components.append(component)
                logger.debug(f"{scorer_name}: {component.value:.3f} (confidence: {component.confidence:.3f})")
            except Exception as e:
                logger.error(f"Error computing {scorer_name} score: {e}")
                # Add a default component to maintain structure
                score_components.append(ScoreComponent(
                    name=scorer_name,
                    value=0.0,
                    confidence=0.0,
                    weight=scorer.get_scorer_info().get('weight', 0.1),
                    metadata={'error': str(e)}
                ))
        
        # Aggregate scores
        result = self.aggregator.aggregate_scores(score_components, method='confidence_weighted')
        
        logger.info(f"Session evaluation completed: {result.overall_score:.3f} "
                   f"(confidence: {result.confidence_interval.confidence_level:.3f})")
        
        return result
    
    def get_evaluator_info(self) -> Dict[str, Any]:
        """Get information about all scorers and evaluation framework."""
        return {
            'framework': 'Six-Dimensional Indian Classical Music Evaluation',
            'version': '1.0.0',
            'scorers': {name: scorer.get_scorer_info() for name, scorer in self.scorers.items()},
            'aggregation_method': 'confidence_weighted',
            'total_weight': sum(scorer.get_scorer_info().get('weight', 0) for scorer in self.scorers.values())
        }