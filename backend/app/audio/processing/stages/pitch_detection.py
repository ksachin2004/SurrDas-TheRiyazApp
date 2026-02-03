"""
Multi-Algorithm Pitch Detection Stage

Third stage of the audio processing pipeline. Applies multiple pitch detection
algorithms in parallel for robust consensus-based pitch tracking.
"""

import numpy as np
from typing import Dict, Any, Tuple
import logging

from ..algorithms.pitch_detection import (
    PyinPitchDetector,
    YinPitchDetector,
    AutocorrelationPitchDetector
)
from ..algorithms.consensus import ConsensusAlgorithm
from ..exceptions import PitchDetectionError

logger = logging.getLogger(__name__)


class PitchDetectionStage:
    """
    Multi-algorithm pitch detection stage.
    
    Responsibilities:
    - Apply pYIN (primary algorithm)
    - Apply YIN (secondary validation)
    - Apply autocorrelation (tertiary check)
    - Detect octave errors between algorithms
    - Provide frame-level pitch estimates with confidence scores
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Initialize pitch detection algorithms
        self.pyin_detector = PyinPitchDetector(config)
        self.yin_detector = YinPitchDetector(config)
        self.autocorr_detector = AutocorrelationPitchDetector(config)
        
        # Initialize consensus algorithm
        self.consensus_algorithm = ConsensusAlgorithm(config)
        
        # Processing parameters
        self.enable_parallel_processing = config.get('enable_parallel_processing', False)
        self.save_individual_results = config.get('save_individual_results', True)
        
    def process(self, processed_audio: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process pitch detection using multiple algorithms.
        
        Args:
            processed_audio: Pre-processed audio data
            context: Processing context
            
        Returns:
            Dictionary containing pitch detection results
            
        Raises:
            PitchDetectionError: If pitch detection fails
        """
        logger.info("Starting multi-algorithm pitch detection")
        
        try:
            audio_samples = processed_audio['processed_samples']
            
            # Apply all pitch detection algorithms
            pitch_results = self._apply_pitch_detection_algorithms(audio_samples)
            
            # Compute consensus
            consensus_results = self._compute_consensus(pitch_results)
            
            # Validate results
            self._validate_pitch_results(consensus_results)
            
            # Prepare output
            output = {
                'individual_algorithms': pitch_results if self.save_individual_results else {},
                'consensus_results': consensus_results,
                'processing_metadata': {
                    'algorithms_used': ['pyin', 'yin', 'autocorrelation'],
                    'consensus_method': 'weighted_voting',
                    'total_frames': len(consensus_results['consensus_frames']),
                    'processing_parameters': self._get_processing_parameters()
                }
            }
            
            self._log_pitch_detection_results(output)
            
            return output
            
        except Exception as e:
            logger.error(f"Pitch detection failed: {e}")
            raise PitchDetectionError(f"Multi-algorithm pitch detection failed: {e}") from e
    
    def _apply_pitch_detection_algorithms(self, audio_samples: np.ndarray) -> Dict[str, Any]:
        """
        Apply all pitch detection algorithms to the audio.
        
        Args:
            audio_samples: Pre-processed audio samples
            
        Returns:
            Dictionary containing results from all algorithms
        """
        logger.debug("Applying pitch detection algorithms")
        
        results = {}
        
        # Apply pYIN (primary algorithm)
        logger.debug("Running pYIN pitch detection")
        try:
            pyin_freq, pyin_conf = self.pyin_detector.detect_pitch(audio_samples)
            results['pyin'] = {
                'frequencies': pyin_freq,
                'confidences': pyin_conf,
                'algorithm': 'pyin',
                'success': True,
                'error': None
            }
            logger.debug(f"pYIN completed: {np.sum(pyin_freq > 0)} voiced frames")
        except Exception as e:
            logger.warning(f"pYIN failed: {e}")
            results['pyin'] = {
                'frequencies': np.array([]),
                'confidences': np.array([]),
                'algorithm': 'pyin',
                'success': False,
                'error': str(e)
            }
        
        # Apply YIN (secondary algorithm)
        logger.debug("Running YIN pitch detection")
        try:
            yin_freq, yin_conf = self.yin_detector.detect_pitch(audio_samples)
            results['yin'] = {
                'frequencies': yin_freq,
                'confidences': yin_conf,
                'algorithm': 'yin',
                'success': True,
                'error': None
            }
            logger.debug(f"YIN completed: {np.sum(yin_freq > 0)} voiced frames")
        except Exception as e:
            logger.warning(f"YIN failed: {e}")
            results['yin'] = {
                'frequencies': np.array([]),
                'confidences': np.array([]),
                'algorithm': 'yin',
                'success': False,
                'error': str(e)
            }
        
        # Apply Autocorrelation (tertiary algorithm)
        logger.debug("Running autocorrelation pitch detection")
        try:
            autocorr_freq, autocorr_conf = self.autocorr_detector.detect_pitch(audio_samples)
            results['autocorr'] = {
                'frequencies': autocorr_freq,
                'confidences': autocorr_conf,
                'algorithm': 'autocorrelation',
                'success': True,
                'error': None
            }
            logger.debug(f"Autocorrelation completed: {np.sum(autocorr_freq > 0)} voiced frames")
        except Exception as e:
            logger.warning(f"Autocorrelation failed: {e}")
            results['autocorr'] = {
                'frequencies': np.array([]),
                'confidences': np.array([]),
                'algorithm': 'autocorrelation',
                'success': False,
                'error': str(e)
            }
        
        # Check if at least one algorithm succeeded
        successful_algorithms = [name for name, result in results.items() if result['success']]
        
        if not successful_algorithms:
            raise PitchDetectionError("All pitch detection algorithms failed")
        
        logger.info(f"Pitch detection completed with {len(successful_algorithms)} successful algorithms")
        
        return results
    
    def _compute_consensus(self, pitch_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compute consensus from multiple algorithm results.
        
        Args:
            pitch_results: Results from individual algorithms
            
        Returns:
            Consensus pitch detection results
        """
        logger.debug("Computing pitch detection consensus")
        
        # Extract successful results
        pyin_results = self._extract_algorithm_results(pitch_results, 'pyin')
        yin_results = self._extract_algorithm_results(pitch_results, 'yin')
        autocorr_results = self._extract_algorithm_results(pitch_results, 'autocorr')
        
        # Compute consensus
        consensus_results = self.consensus_algorithm.compute_consensus(
            pyin_results, yin_results, autocorr_results
        )
        
        logger.debug(f"Consensus computed for {len(consensus_results['consensus_frames'])} frames")
        
        return consensus_results
    
    def _extract_algorithm_results(self, pitch_results: Dict[str, Any], algorithm: str) -> Tuple[np.ndarray, np.ndarray]:
        """
        Extract frequency and confidence arrays for a specific algorithm.
        
        Args:
            pitch_results: All algorithm results
            algorithm: Algorithm name
            
        Returns:
            Tuple of (frequencies, confidences)
        """
        if algorithm in pitch_results and pitch_results[algorithm]['success']:
            return (
                pitch_results[algorithm]['frequencies'],
                pitch_results[algorithm]['confidences']
            )
        else:
            # Return empty arrays if algorithm failed
            return np.array([]), np.array([])
    
    def _validate_pitch_results(self, consensus_results: Dict[str, Any]) -> None:
        """
        Validate pitch detection results for quality and consistency.
        
        Args:
            consensus_results: Consensus pitch detection results
            
        Raises:
            PitchDetectionError: If validation fails
        """
        frames = consensus_results['consensus_frames']
        statistics = consensus_results['statistics']
        
        if not frames:
            raise PitchDetectionError("No pitch detection frames generated")
        
        # Check for reasonable amount of voiced content
        voiced_percentage = statistics.get('voiced_percentage', 0)
        if voiced_percentage < 5:  # Less than 5% voiced content
            logger.warning(f"Very low voiced content: {voiced_percentage:.1f}%")
        
        # Check for reasonable confidence levels
        avg_confidence = statistics.get('average_confidence', 0)
        if avg_confidence < 0.2:
            logger.warning(f"Low average confidence: {avg_confidence:.2f}")
        
        # Check for excessive octave errors
        octave_errors = statistics.get('octave_errors_detected', 0)
        if octave_errors > len(frames) * 0.1:  # More than 10% octave errors
            logger.warning(f"High octave error rate: {octave_errors}/{len(frames)} frames")
        
        logger.debug("Pitch detection results validation passed")
    
    def _get_processing_parameters(self) -> Dict[str, Any]:
        """Get current processing parameters for metadata."""
        return {
            'target_sample_rate': self.config['target_sample_rate'],
            'frame_size': self.config['frame_size'],
            'hop_length': self.config['hop_length'],
            'frequency_range': self.config['frequency_range'],
            'pyin_threshold': self.config.get('pyin_threshold', 0.1),
            'yin_threshold': self.config.get('yin_threshold', 0.15),
            'confidence_threshold': self.config.get('confidence_threshold', 0.3)
        }
    
    def _log_pitch_detection_results(self, output: Dict[str, Any]) -> None:
        """Log pitch detection results for monitoring."""
        
        consensus_results = output['consensus_results']
        statistics = consensus_results['statistics']
        metadata = output['processing_metadata']
        
        logger.info("Pitch detection results:")
        logger.info(f"  Total frames: {metadata['total_frames']}")
        logger.info(f"  Voiced frames: {statistics.get('voiced_frames', 0)} ({statistics.get('voiced_percentage', 0):.1f}%)")
        logger.info(f"  Average confidence: {statistics.get('average_confidence', 0):.2f}")
        logger.info(f"  Algorithm agreement: {statistics.get('average_agreement', 0):.2f}")
        logger.info(f"  Frequency range: {statistics.get('frequency_range_hz', (0, 0))}")
        logger.info(f"  Octave errors detected: {statistics.get('octave_errors_detected', 0)}")
        logger.info(f"  High confidence frames: {statistics.get('high_confidence_frames', 0)}")
        
        # Log individual algorithm success rates
        if 'individual_algorithms' in output:
            for algo_name, algo_result in output['individual_algorithms'].items():
                status = "✓" if algo_result['success'] else "✗"
                logger.info(f"  {algo_name}: {status}")
                if not algo_result['success']:
                    logger.warning(f"    Error: {algo_result['error']}")