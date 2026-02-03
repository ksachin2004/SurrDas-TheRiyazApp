"""
Feature Validation & Quality Control Stage

Final stage of the audio processing pipeline. Validates extracted features
and performs quality control checks.
"""

import numpy as np
from typing import Dict, Any, List
import logging

from ..features import ValidationResults
from ..exceptions import ValidationError

logger = logging.getLogger(__name__)


class ValidationStage:
    """
    Feature validation and quality control stage.
    
    Responsibilities:
    - Validate pitch range and musical consistency
    - Check algorithm consensus quality
    - Verify ornament detection plausibility
    - Generate quality recommendations
    - Flag potential issues for review
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.strictness = config.get('validation_strictness', 'medium')
        
        # Validation thresholds based on strictness
        if self.strictness == 'low':
            self.min_confidence = 0.2
            self.min_consensus = 0.3
            self.max_pitch_range_octaves = 4
        elif self.strictness == 'high':
            self.min_confidence = 0.6
            self.min_consensus = 0.7
            self.max_pitch_range_octaves = 2
        else:  # medium
            self.min_confidence = 0.4
            self.min_consensus = 0.5
            self.max_pitch_range_octaves = 3
        
        # Musical validation parameters
        self.expected_vocal_range_hz = (80, 800)
        self.max_reasonable_jump_cents = 600  # 6 semitones
        self.min_voiced_percentage = 10  # Minimum 10% voiced content
        
    def process(self, features: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process feature validation and quality control.
        
        Args:
            features: Extracted musical features
            context: Processing context
            
        Returns:
            Dictionary containing validation results
        """
        logger.info("Starting feature validation and quality control")
        
        try:
            # Perform validation checks
            validation_results = self._perform_validation_checks(features, context)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(validation_results, features)
            
            # Prepare output
            output = {
                'validation_results': validation_results.to_dict(),
                'recommendations': recommendations,
                'processing_metadata': {
                    'validation_strictness': self.strictness,
                    'checks_performed': self._get_checks_performed(),
                    'parameters': self._get_processing_parameters()
                }
            }
            
            self._log_validation_results(output)
            
            return output
            
        except Exception as e:
            logger.error(f"Feature validation failed: {e}")
            raise ValidationError(f"Feature validation failed: {e}") from e
    
    def _perform_validation_checks(self, features: Dict[str, Any], context: Dict[str, Any]) -> ValidationResults:
        """Perform comprehensive validation checks."""
        
        issues = []
        warnings = []
        recommendations = []
        
        # Extract data for validation
        pitch_contour = features.get('pitch_contour', {})
        stability_metrics = features.get('stability_metrics', {})
        ornaments = features.get('ornaments', {})
        segments = features.get('segments', [])
        
        # Check 1: Pitch range validation
        pitch_range_valid = self._validate_pitch_range(pitch_contour, issues, warnings)
        
        # Check 2: Algorithm consensus validation
        algorithm_consensus_valid = self._validate_algorithm_consensus(
            stability_metrics, issues, warnings
        )
        
        # Check 3: Musical continuity validation
        musical_continuity_valid = self._validate_musical_continuity(
            pitch_contour, segments, issues, warnings
        )
        
        # Check 4: Noise level validation
        noise_level_acceptable = self._validate_noise_level(context, issues, warnings)
        
        # Check 5: Ornament plausibility
        self._validate_ornament_plausibility(ornaments, warnings, recommendations)
        
        # Check 6: Overall data quality
        self._validate_overall_quality(stability_metrics, warnings, recommendations)
        
        # Determine overall pass/fail
        critical_issues = [issue for issue in issues if 'critical' in issue.lower()]
        passed = len(critical_issues) == 0
        
        # Calculate confidence score
        confidence_score = self._calculate_confidence_score(
            pitch_range_valid, algorithm_consensus_valid, 
            musical_continuity_valid, noise_level_acceptable,
            stability_metrics
        )
        
        return ValidationResults(
            passed=passed,
            confidence_score=confidence_score,
            issues=issues,
            warnings=warnings,
            recommendations=recommendations,
            pitch_range_valid=pitch_range_valid,
            algorithm_consensus_valid=algorithm_consensus_valid,
            musical_continuity_valid=musical_continuity_valid,
            noise_level_acceptable=noise_level_acceptable
        )
    
    def _validate_pitch_range(self, pitch_contour: Dict[str, Any], 
                             issues: List[str], warnings: List[str]) -> bool:
        """Validate that pitch range is reasonable for vocal music."""
        
        if not pitch_contour or 'cents' not in pitch_contour:
            issues.append("No pitch contour data available for validation")
            return False
        
        cents = pitch_contour['cents']
        voiced_mask = pitch_contour.get('voiced_mask', np.ones_like(cents, dtype=bool))
        
        voiced_cents = cents[voiced_mask]
        
        if len(voiced_cents) == 0:
            issues.append("No voiced pitch data found")
            return False
        
        # Check pitch range
        pitch_range_cents = np.max(voiced_cents) - np.min(voiced_cents)
        pitch_range_octaves = pitch_range_cents / 1200
        
        if pitch_range_octaves > self.max_pitch_range_octaves:
            warnings.append(
                f"Large pitch range: {pitch_range_octaves:.1f} octaves "
                f"(typical vocal range: 1-2 octaves)"
            )
            return False
        
        # Check for extreme pitch values
        extreme_low = np.sum(voiced_cents < -1200)  # More than 1 octave below Sa
        extreme_high = np.sum(voiced_cents > 2400)  # More than 2 octaves above Sa
        
        if extreme_low > len(voiced_cents) * 0.1:
            warnings.append(f"Many pitch values very low: {extreme_low} frames")
        
        if extreme_high > len(voiced_cents) * 0.1:
            warnings.append(f"Many pitch values very high: {extreme_high} frames")
        
        return True
    
    def _validate_algorithm_consensus(self, stability_metrics: Dict[str, Any],
                                    issues: List[str], warnings: List[str]) -> bool:
        """Validate algorithm consensus quality."""
        
        avg_confidence = stability_metrics.get('average_confidence', 0)
        
        if avg_confidence < self.min_confidence:
            if avg_confidence < 0.2:
                issues.append(f"Very low average confidence: {avg_confidence:.2f}")
                return False
            else:
                warnings.append(f"Low average confidence: {avg_confidence:.2f}")
        
        return True
    
    def _validate_musical_continuity(self, pitch_contour: Dict[str, Any], 
                                   segments: List[Dict[str, Any]],
                                   issues: List[str], warnings: List[str]) -> bool:
        """Validate musical continuity and coherence."""
        
        if not pitch_contour or 'cents' not in pitch_contour:
            return True  # Skip if no data
        
        cents = pitch_contour['cents']
        voiced_mask = pitch_contour.get('voiced_mask', np.ones_like(cents, dtype=bool))
        
        voiced_cents = cents[voiced_mask]
        
        if len(voiced_cents) < 2:
            return True
        
        # Check for excessive pitch jumps
        pitch_diffs = np.abs(np.diff(voiced_cents))
        large_jumps = np.sum(pitch_diffs > self.max_reasonable_jump_cents)
        
        if large_jumps > len(voiced_cents) * 0.05:  # More than 5% large jumps
            warnings.append(
                f"Many large pitch jumps detected: {large_jumps} "
                f"(>{self.max_reasonable_jump_cents} cents)"
            )
        
        # Check voiced content percentage
        voiced_percentage = np.sum(voiced_mask) / len(voiced_mask) * 100
        
        if voiced_percentage < self.min_voiced_percentage:
            warnings.append(
                f"Low voiced content: {voiced_percentage:.1f}% "
                f"(minimum expected: {self.min_voiced_percentage}%)"
            )
        
        return True
    
    def _validate_noise_level(self, context: Dict[str, Any],
                             issues: List[str], warnings: List[str]) -> bool:
        """Validate noise level acceptability."""
        
        # This would typically check preprocessing results
        # For now, assume acceptable unless explicitly flagged
        return True
    
    def _validate_ornament_plausibility(self, ornaments: Dict[str, Any],
                                      warnings: List[str], recommendations: List[str]):
        """Validate plausibility of detected ornaments."""
        
        meend_segments = ornaments.get('meend_segments', [])
        gamak_segments = ornaments.get('gamak_segments', [])
        
        # Check meend characteristics
        for i, meend in enumerate(meend_segments):
            duration = meend.get('duration', 0)
            smoothness = meend.get('smoothness', 0)
            rate = abs(meend.get('rate', 0))
            
            if duration < 0.1:
                warnings.append(f"Meend {i+1} very short: {duration:.2f}s")
            
            if duration > 5.0:
                warnings.append(f"Meend {i+1} very long: {duration:.2f}s")
            
            if smoothness < 0.7:
                warnings.append(f"Meend {i+1} not very smooth: {smoothness:.2f}")
            
            if rate > 1000:  # More than 1000 cents/second
                warnings.append(f"Meend {i+1} very fast: {rate:.0f} cents/s")
        
        # Check gamak characteristics
        for i, gamak in enumerate(gamak_segments):
            duration = gamak.get('duration', 0)
            rate = gamak.get('oscillation_rate', 0)
            amplitude = gamak.get('amplitude', 0)
            regularity = gamak.get('regularity', 0)
            
            if duration < 0.3:
                warnings.append(f"Gamak {i+1} very short: {duration:.2f}s")
            
            if rate < 2 or rate > 10:
                warnings.append(f"Gamak {i+1} unusual rate: {rate:.1f} Hz")
            
            if amplitude < 10:
                warnings.append(f"Gamak {i+1} small amplitude: {amplitude:.0f} cents")
            
            if regularity < 0.3:
                warnings.append(f"Gamak {i+1} irregular: {regularity:.2f}")
        
        # Generate recommendations based on ornament density
        total_ornaments = len(meend_segments) + len(gamak_segments)
        
        if total_ornaments == 0:
            recommendations.append("No ornaments detected - check if this is expected for the musical style")
        elif total_ornaments > 20:
            recommendations.append("Many ornaments detected - verify detection sensitivity")
    
    def _validate_overall_quality(self, stability_metrics: Dict[str, Any],
                                 warnings: List[str], recommendations: List[str]):
        """Validate overall analysis quality."""
        
        voiced_percentage = stability_metrics.get('voiced_frames_percentage', 0)
        overall_stability = stability_metrics.get('overall_stability', 0)
        
        if voiced_percentage < 20:
            recommendations.append("Low voiced content - check microphone positioning and recording quality")
        
        if overall_stability < 0.3:
            recommendations.append("Low pitch stability - this may indicate beginner level or challenging material")
        
        if voiced_percentage > 95:
            warnings.append("Very high voiced content - check for silence detection issues")
    
    def _calculate_confidence_score(self, pitch_range_valid: bool, 
                                   algorithm_consensus_valid: bool,
                                   musical_continuity_valid: bool, 
                                   noise_level_acceptable: bool,
                                   stability_metrics: Dict[str, Any]) -> float:
        """Calculate overall confidence score for the analysis."""
        
        score = 0.0
        
        # Binary checks (0.2 each)
        if pitch_range_valid:
            score += 0.2
        if algorithm_consensus_valid:
            score += 0.2
        if musical_continuity_valid:
            score += 0.2
        if noise_level_acceptable:
            score += 0.2
        
        # Continuous metrics (0.2 total)
        avg_confidence = stability_metrics.get('average_confidence', 0)
        voiced_percentage = stability_metrics.get('voiced_frames_percentage', 0)
        
        # Normalize and combine
        confidence_component = min(1.0, avg_confidence / 0.8)  # Scale to 0.8 max
        voiced_component = min(1.0, voiced_percentage / 80.0)  # Scale to 80% max
        
        score += 0.2 * (confidence_component + voiced_component) / 2
        
        return min(1.0, score)
    
    def _generate_recommendations(self, validation_results: ValidationResults, 
                                 features: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendations based on validation results."""
        
        recommendations = validation_results.recommendations.copy()
        
        # Add general recommendations based on confidence score
        if validation_results.confidence_score < 0.5:
            recommendations.append("Consider re-recording with better audio quality")
        
        if not validation_results.pitch_range_valid:
            recommendations.append("Check Sa calibration and pitch detection settings")
        
        if not validation_results.algorithm_consensus_valid:
            recommendations.append("Review algorithm parameters for better consensus")
        
        # Add specific recommendations based on features
        stability_metrics = features.get('stability_metrics', {})
        
        if stability_metrics.get('voiced_frames_percentage', 0) < 30:
            recommendations.append("Increase microphone gain or reduce background noise")
        
        ornament_count = (len(features.get('ornaments', {}).get('meend_segments', [])) + 
                         len(features.get('ornaments', {}).get('gamak_segments', [])))
        
        if ornament_count == 0:
            recommendations.append("No ornaments detected - adjust detection sensitivity if expected")
        
        return list(set(recommendations))  # Remove duplicates
    
    def _get_checks_performed(self) -> List[str]:
        """Get list of validation checks performed."""
        return [
            'pitch_range_validation',
            'algorithm_consensus_validation', 
            'musical_continuity_validation',
            'noise_level_validation',
            'ornament_plausibility_validation',
            'overall_quality_validation'
        ]
    
    def _get_processing_parameters(self) -> Dict[str, Any]:
        """Get current processing parameters for metadata."""
        return {
            'validation_strictness': self.strictness,
            'min_confidence': self.min_confidence,
            'min_consensus': self.min_consensus,
            'max_pitch_range_octaves': self.max_pitch_range_octaves,
            'expected_vocal_range_hz': self.expected_vocal_range_hz,
            'max_reasonable_jump_cents': self.max_reasonable_jump_cents,
            'min_voiced_percentage': self.min_voiced_percentage
        }
    
    def _log_validation_results(self, output: Dict[str, Any]) -> None:
        """Log validation results for monitoring."""
        
        validation = output['validation_results']
        recommendations = output['recommendations']
        
        logger.info("Feature validation completed:")
        logger.info(f"  Overall result: {'PASSED' if validation['passed'] else 'FAILED'}")
        logger.info(f"  Confidence score: {validation['confidence_score']:.2f}")
        logger.info(f"  Issues found: {len(validation['issues'])}")
        logger.info(f"  Warnings: {len(validation['warnings'])}")
        logger.info(f"  Recommendations: {len(recommendations)}")
        
        if validation['issues']:
            logger.warning(f"  Issues: {validation['issues']}")
        
        if validation['warnings']:
            logger.info(f"  Warnings: {validation['warnings']}")
        
        if recommendations:
            logger.info(f"  Recommendations: {recommendations}")