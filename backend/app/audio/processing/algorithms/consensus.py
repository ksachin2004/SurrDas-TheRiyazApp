"""
Consensus Algorithm for Pitch Detection

Combines results from multiple pitch detection algorithms to produce
robust, reliable pitch estimates with confidence scoring.
"""

import numpy as np
from typing import Dict, List, Tuple, Any
import logging

logger = logging.getLogger(__name__)


class ConsensusAlgorithm:
    """
    Multi-algorithm consensus system for robust pitch detection.
    
    Combines results from pYIN, YIN, and autocorrelation algorithms
    using weighted voting and confidence-based validation.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Algorithm weights (should sum to 1.0)
        self.weights = {
            'pyin': config.get('pyin_weight', 0.5),      # 50% - primary algorithm
            'yin': config.get('yin_weight', 0.3),        # 30% - secondary validation
            'autocorr': config.get('autocorr_weight', 0.2)  # 20% - tertiary check
        }
        
        # Consensus parameters
        self.min_confidence = config.get('confidence_threshold', 0.3)
        self.max_frequency_deviation = config.get('max_freq_deviation_cents', 50)  # cents
        self.octave_error_threshold = config.get('octave_error_threshold', 0.8)  # ratio threshold
        
    def compute_consensus(
        self,
        pyin_results: Tuple[np.ndarray, np.ndarray],
        yin_results: Tuple[np.ndarray, np.ndarray],
        autocorr_results: Tuple[np.ndarray, np.ndarray]
    ) -> Dict[str, Any]:
        """
        Compute consensus pitch from multiple algorithm results.
        
        Args:
            pyin_results: (frequencies, confidences) from pYIN
            yin_results: (frequencies, confidences) from YIN
            autocorr_results: (frequencies, confidences) from autocorrelation
            
        Returns:
            Dictionary containing consensus results and metadata
        """
        pyin_freq, pyin_conf = pyin_results
        yin_freq, yin_conf = yin_results
        autocorr_freq, autocorr_conf = autocorr_results
        
        # Ensure all arrays have the same length
        min_length = min(len(pyin_freq), len(yin_freq), len(autocorr_freq))
        pyin_freq = pyin_freq[:min_length]
        pyin_conf = pyin_conf[:min_length]
        yin_freq = yin_freq[:min_length]
        yin_conf = yin_conf[:min_length]
        autocorr_freq = autocorr_freq[:min_length]
        autocorr_conf = autocorr_conf[:min_length]
        
        consensus_frames = []
        
        for i in range(min_length):
            frame_result = self._compute_frame_consensus(
                i,
                (pyin_freq[i], pyin_conf[i]),
                (yin_freq[i], yin_conf[i]),
                (autocorr_freq[i], autocorr_conf[i])
            )
            consensus_frames.append(frame_result)
        
        # Apply temporal smoothing
        consensus_frames = self._apply_temporal_smoothing(consensus_frames)
        
        # Compute overall statistics
        statistics = self._compute_consensus_statistics(consensus_frames)
        
        return {
            'consensus_frames': consensus_frames,
            'statistics': statistics,
            'algorithm_weights': self.weights,
            'processing_metadata': {
                'total_frames': len(consensus_frames),
                'voiced_frames': sum(1 for f in consensus_frames if f['voiced_probability'] > 0.5),
                'high_confidence_frames': sum(1 for f in consensus_frames if f['consensus_confidence'] > 0.7),
                'octave_errors_detected': sum(1 for f in consensus_frames if f['octave_error_detected'])
            }
        }
    
    def _compute_frame_consensus(
        self,
        frame_idx: int,
        pyin_result: Tuple[float, float],
        yin_result: Tuple[float, float],
        autocorr_result: Tuple[float, float]
    ) -> Dict[str, Any]:
        """Compute consensus for a single frame."""
        
        pyin_freq, pyin_conf = pyin_result
        yin_freq, yin_conf = yin_result
        autocorr_freq, autocorr_conf = autocorr_result
        
        # Collect algorithm results
        algorithms = [
            ('pyin', pyin_freq, pyin_conf, self.weights['pyin']),
            ('yin', yin_freq, yin_conf, self.weights['yin']),
            ('autocorr', autocorr_freq, autocorr_conf, self.weights['autocorr'])
        ]
        
        # Filter out unvoiced estimates (frequency = 0)
        voiced_algorithms = [
            (name, freq, conf, weight) 
            for name, freq, conf, weight in algorithms 
            if freq > 0 and conf > 0
        ]
        
        if not voiced_algorithms:
            # No voiced estimates
            return {
                'frame_index': frame_idx,
                'consensus_frequency': 0.0,
                'consensus_confidence': 0.0,
                'voiced_probability': 0.0,
                'algorithm_agreement': 0.0,
                'octave_error_detected': False,
                'pyin_frequency': pyin_freq,
                'pyin_confidence': pyin_conf,
                'yin_frequency': yin_freq,
                'yin_confidence': yin_conf,
                'autocorr_frequency': autocorr_freq,
                'autocorr_confidence': autocorr_conf
            }
        
        # Check for octave errors
        octave_error_detected = self._detect_octave_errors(voiced_algorithms)
        
        # If octave error detected, try to correct it
        if octave_error_detected:
            voiced_algorithms = self._correct_octave_errors(voiced_algorithms)
        
        # Compute weighted consensus
        consensus_freq, consensus_conf = self._weighted_consensus(voiced_algorithms)
        
        # Compute algorithm agreement
        agreement = self._compute_algorithm_agreement(voiced_algorithms)
        
        # Compute voiced probability
        voiced_prob = self._compute_voiced_probability(algorithms)
        
        return {
            'frame_index': frame_idx,
            'consensus_frequency': consensus_freq,
            'consensus_confidence': consensus_conf,
            'voiced_probability': voiced_prob,
            'algorithm_agreement': agreement,
            'octave_error_detected': octave_error_detected,
            'pyin_frequency': pyin_freq,
            'pyin_confidence': pyin_conf,
            'yin_frequency': yin_freq,
            'yin_confidence': yin_conf,
            'autocorr_frequency': autocorr_freq,
            'autocorr_confidence': autocorr_conf
        }
    
    def _detect_octave_errors(self, algorithms: List[Tuple[str, float, float, float]]) -> bool:
        """
        Detect potential octave errors between algorithms.
        
        Args:
            algorithms: List of (name, frequency, confidence, weight) tuples
            
        Returns:
            True if octave error is detected
        """
        if len(algorithms) < 2:
            return False
        
        frequencies = [freq for _, freq, _, _ in algorithms]
        
        # Check for 2:1 or 1:2 ratios between frequencies
        for i, freq1 in enumerate(frequencies):
            for j, freq2 in enumerate(frequencies[i+1:], i+1):
                ratio = freq1 / freq2
                
                # Check for octave relationships (2:1 or 1:2)
                if (self.octave_error_threshold < ratio < 1/self.octave_error_threshold or
                    1/self.octave_error_threshold < 1/ratio < self.octave_error_threshold):
                    
                    # Potential octave error detected
                    logger.debug(f"Potential octave error: {freq1:.1f} Hz vs {freq2:.1f} Hz (ratio: {ratio:.2f})")
                    return True
        
        return False
    
    def _correct_octave_errors(self, algorithms: List[Tuple[str, float, float, float]]) -> List[Tuple[str, float, float, float]]:
        """
        Attempt to correct detected octave errors.
        
        This is a simplified correction that prefers the frequency
        that maintains musical continuity and has higher confidence.
        """
        if len(algorithms) < 2:
            return algorithms
        
        # For now, use a simple heuristic: prefer the most confident algorithm
        # In a full implementation, this would use spectral analysis and
        # musical context to make better decisions
        
        corrected = []
        max_conf_algo = max(algorithms, key=lambda x: x[2])  # highest confidence
        
        for name, freq, conf, weight in algorithms:
            # Check if this frequency is an octave error relative to the most confident
            ratio = freq / max_conf_algo[1]
            
            if 1.8 < ratio < 2.2:  # Likely octave up error
                corrected_freq = freq / 2
                logger.debug(f"Corrected octave error: {freq:.1f} -> {corrected_freq:.1f} Hz")
                corrected.append((name, corrected_freq, conf * 0.8, weight))  # Reduce confidence
            elif 0.45 < ratio < 0.55:  # Likely octave down error
                corrected_freq = freq * 2
                logger.debug(f"Corrected octave error: {freq:.1f} -> {corrected_freq:.1f} Hz")
                corrected.append((name, corrected_freq, conf * 0.8, weight))  # Reduce confidence
            else:
                corrected.append((name, freq, conf, weight))
        
        return corrected
    
    def _weighted_consensus(self, algorithms: List[Tuple[str, float, float, float]]) -> Tuple[float, float]:
        """
        Compute weighted consensus frequency and confidence.
        
        Args:
            algorithms: List of (name, frequency, confidence, weight) tuples
            
        Returns:
            Tuple of (consensus_frequency, consensus_confidence)
        """
        if not algorithms:
            return 0.0, 0.0
        
        # Weighted average with confidence scaling
        total_weight = sum(conf * weight for _, _, conf, weight in algorithms)
        
        if total_weight == 0:
            return 0.0, 0.0
        
        consensus_freq = sum(freq * conf * weight for _, freq, conf, weight in algorithms) / total_weight
        
        # Consensus confidence is the weighted average confidence
        weight_sum = sum(weight for _, _, _, weight in algorithms)
        consensus_conf = total_weight / weight_sum if weight_sum > 0 else 0.0
        
        return consensus_freq, min(1.0, consensus_conf)
    
    def _compute_algorithm_agreement(self, algorithms: List[Tuple[str, float, float, float]]) -> float:
        """
        Compute how well algorithms agree with each other.
        
        Args:
            algorithms: List of (name, frequency, confidence, weight) tuples
            
        Returns:
            Agreement score (0-1)
        """
        if len(algorithms) < 2:
            return 1.0 if algorithms else 0.0
        
        frequencies = [freq for _, freq, _, _ in algorithms]
        
        # Compute coefficient of variation (std/mean) in cents
        if len(frequencies) > 1:
            mean_freq = np.mean(frequencies)
            if mean_freq > 0:
                # Convert to cents for musical relevance
                cents_deviations = [1200 * np.log2(freq / mean_freq) for freq in frequencies]
                std_cents = np.std(cents_deviations)
                
                # Agreement decreases with deviation
                # 50 cents deviation = 0.5 agreement, 100 cents = 0.0 agreement
                agreement = max(0.0, 1.0 - std_cents / self.max_frequency_deviation)
                return agreement
        
        return 1.0
    
    def _compute_voiced_probability(self, algorithms: List[Tuple[str, float, float, float]]) -> float:
        """
        Compute probability that the frame contains voiced content.
        
        Args:
            algorithms: List of (name, frequency, confidence, weight) tuples
            
        Returns:
            Voiced probability (0-1)
        """
        voiced_votes = []
        
        for name, freq, conf, weight in algorithms:
            if freq > 0 and conf > self.min_confidence:
                voiced_votes.append(conf * weight)
            else:
                voiced_votes.append(0.0)
        
        # Weighted average of voiced votes
        total_weight = sum(weight for _, _, _, weight in algorithms)
        if total_weight > 0:
            voiced_prob = sum(voiced_votes) / total_weight
        else:
            voiced_prob = 0.0
        
        return min(1.0, voiced_prob)
    
    def _apply_temporal_smoothing(self, frames: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Apply temporal smoothing to reduce isolated errors.
        
        Args:
            frames: List of frame consensus results
            
        Returns:
            Smoothed frame results
        """
        if len(frames) < 5:
            return frames
        
        smoothed_frames = frames.copy()
        
        # Apply median filter to consensus frequencies
        frequencies = [f['consensus_frequency'] for f in frames]
        confidences = [f['consensus_confidence'] for f in frames]
        
        # 5-frame median filter
        for i in range(2, len(frames) - 2):
            window_freqs = frequencies[i-2:i+3]
            window_confs = confidences[i-2:i+3]
            
            # Only smooth if current frame has low confidence
            if confidences[i] < 0.5:
                # Use median of neighboring frequencies
                voiced_freqs = [f for f in window_freqs if f > 0]
                if len(voiced_freqs) >= 3:
                    median_freq = np.median(voiced_freqs)
                    smoothed_frames[i]['consensus_frequency'] = median_freq
                    smoothed_frames[i]['consensus_confidence'] = min(0.7, np.mean(window_confs))
        
        return smoothed_frames
    
    def _compute_consensus_statistics(self, frames: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Compute overall statistics for the consensus results."""
        
        if not frames:
            return {}
        
        frequencies = [f['consensus_frequency'] for f in frames if f['consensus_frequency'] > 0]
        confidences = [f['consensus_confidence'] for f in frames]
        agreements = [f['algorithm_agreement'] for f in frames]
        voiced_probs = [f['voiced_probability'] for f in frames]
        
        return {
            'total_frames': len(frames),
            'voiced_frames': len(frequencies),
            'voiced_percentage': len(frequencies) / len(frames) * 100,
            'average_confidence': np.mean(confidences) if confidences else 0.0,
            'average_agreement': np.mean(agreements) if agreements else 0.0,
            'average_voiced_probability': np.mean(voiced_probs) if voiced_probs else 0.0,
            'frequency_range_hz': (min(frequencies), max(frequencies)) if frequencies else (0, 0),
            'octave_errors_detected': sum(1 for f in frames if f['octave_error_detected']),
            'high_confidence_frames': sum(1 for f in frames if f['consensus_confidence'] > 0.7),
            'reliable_frames': sum(1 for f in frames if f['consensus_confidence'] >= self.min_confidence)
        }