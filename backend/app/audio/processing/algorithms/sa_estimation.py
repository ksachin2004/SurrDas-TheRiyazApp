"""
Sa Estimation Algorithm

Algorithm for automatically estimating the reference Sa frequency
from vocal recordings in Indian classical music.
"""

import numpy as np
from typing import Dict, Any, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class SaEstimator:
    """
    Automatic Sa frequency estimation algorithm.
    
    Uses musical knowledge about Indian classical music to identify
    the most likely Sa (tonic) frequency from pitch data.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Sa estimation parameters
        self.min_stability_duration = config.get('auto_sa_min_stability_duration', 1.0)  # seconds
        self.max_deviation_cents = config.get('auto_sa_max_deviation_cents', 20)
        self.min_frequency = config.get('min_sa_frequency', 80)   # Hz
        self.max_frequency = config.get('max_sa_frequency', 400)  # Hz
        
        # Analysis parameters
        self.frame_duration = config.get('hop_length', 512) / config.get('target_sample_rate', 22050)
        
    def estimate_sa(self, pitch_frames: List[Dict[str, Any]]) -> Tuple[float, float]:
        """
        Estimate Sa frequency from pitch frames.
        
        Args:
            pitch_frames: List of pitch detection frames
            
        Returns:
            Tuple of (estimated_sa_hz, confidence_score)
        """
        logger.debug("Starting automatic Sa estimation")
        
        # Extract confident pitch data
        confident_pitches = self._extract_confident_pitches(pitch_frames)
        
        if not confident_pitches:
            logger.warning("No confident pitch data for Sa estimation")
            return 220.0, 0.0  # Default fallback
        
        # Find stable pitch regions
        stable_regions = self._find_stable_pitch_regions(confident_pitches)
        
        if not stable_regions:
            logger.warning("No stable pitch regions found")
            return self._fallback_sa_estimation(confident_pitches), 0.3
        
        # Analyze stable regions for Sa candidates
        sa_candidates = self._analyze_sa_candidates(stable_regions)
        
        # Select best Sa candidate
        best_sa, confidence = self._select_best_sa_candidate(sa_candidates)
        
        logger.info(f"Estimated Sa: {best_sa:.1f} Hz (confidence: {confidence:.2f})")
        
        return best_sa, confidence
    
    def _extract_confident_pitches(self, pitch_frames: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract pitch data with sufficient confidence."""
        confident_pitches = []
        
        for i, frame in enumerate(pitch_frames):
            freq = frame.get('consensus_frequency', 0)
            conf = frame.get('consensus_confidence', 0)
            
            if (freq > 0 and 
                conf > 0.5 and 
                self.min_frequency <= freq <= self.max_frequency):
                
                confident_pitches.append({
                    'timestamp': i * self.frame_duration,
                    'frequency': freq,
                    'confidence': conf,
                    'frame_index': i
                })
        
        logger.debug(f"Extracted {len(confident_pitches)} confident pitch frames")
        
        return confident_pitches
    
    def _find_stable_pitch_regions(self, confident_pitches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Find regions with stable pitch that could represent sustained notes."""
        if not confident_pitches:
            return []
        
        stable_regions = []
        
        # Group nearby frequencies
        frequency_groups = self._group_similar_frequencies(confident_pitches)
        
        for group in frequency_groups:
            if len(group) < int(self.min_stability_duration / self.frame_duration):
                continue  # Too short to be stable
            
            # Analyze temporal distribution
            timestamps = [p['timestamp'] for p in group]
            frequencies = [p['frequency'] for p in group]
            confidences = [p['confidence'] for p in group]
            
            # Check if group represents sustained regions
            sustained_segments = self._find_sustained_segments(group)
            
            for segment in sustained_segments:
                if segment['duration'] >= self.min_stability_duration:
                    stable_regions.append({
                        'mean_frequency': segment['mean_frequency'],
                        'frequency_std': segment['frequency_std'],
                        'duration': segment['duration'],
                        'sample_count': segment['sample_count'],
                        'average_confidence': segment['average_confidence'],
                        'stability_score': segment['stability_score'],
                        'temporal_segments': segment['segments']
                    })
        
        # Sort by stability score
        stable_regions.sort(key=lambda x: x['stability_score'], reverse=True)
        
        logger.debug(f"Found {len(stable_regions)} stable pitch regions")
        
        return stable_regions
    
    def _group_similar_frequencies(self, confident_pitches: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """Group pitches with similar frequencies."""
        if not confident_pitches:
            return []
        
        # Sort by frequency
        sorted_pitches = sorted(confident_pitches, key=lambda x: x['frequency'])
        
        groups = []
        current_group = [sorted_pitches[0]]
        
        for pitch in sorted_pitches[1:]:
            # Check if frequency is close to current group
            group_mean_freq = np.mean([p['frequency'] for p in current_group])
            freq_diff_cents = 1200 * np.log2(pitch['frequency'] / group_mean_freq)
            
            if abs(freq_diff_cents) <= self.max_deviation_cents:
                current_group.append(pitch)
            else:
                # Start new group
                if len(current_group) >= 3:  # Minimum group size
                    groups.append(current_group)
                current_group = [pitch]
        
        # Add last group
        if len(current_group) >= 3:
            groups.append(current_group)
        
        return groups
    
    def _find_sustained_segments(self, frequency_group: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Find sustained segments within a frequency group."""
        if not frequency_group:
            return []
        
        # Sort by timestamp
        sorted_group = sorted(frequency_group, key=lambda x: x['timestamp'])
        
        segments = []
        current_segment = [sorted_group[0]]
        
        for pitch in sorted_group[1:]:
            # Check temporal continuity
            last_timestamp = current_segment[-1]['timestamp']
            time_gap = pitch['timestamp'] - last_timestamp
            
            if time_gap <= 0.2:  # Allow small gaps (200ms)
                current_segment.append(pitch)
            else:
                # Process current segment
                if len(current_segment) >= 3:
                    segment_info = self._analyze_segment(current_segment)
                    segments.append(segment_info)
                
                current_segment = [pitch]
        
        # Process last segment
        if len(current_segment) >= 3:
            segment_info = self._analyze_segment(current_segment)
            segments.append(segment_info)
        
        return segments
    
    def _analyze_segment(self, segment: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze characteristics of a sustained segment."""
        frequencies = [p['frequency'] for p in segment]
        confidences = [p['confidence'] for p in segment]
        timestamps = [p['timestamp'] for p in segment]
        
        mean_frequency = np.mean(frequencies)
        frequency_std = np.std(frequencies)
        duration = timestamps[-1] - timestamps[0] + self.frame_duration
        sample_count = len(segment)
        average_confidence = np.mean(confidences)
        
        # Calculate stability score
        # Higher score for: longer duration, lower frequency variation, higher confidence
        duration_score = min(1.0, duration / 5.0)  # Normalize to 5 seconds
        stability_score_freq = 1.0 / (1.0 + frequency_std / mean_frequency) if mean_frequency > 0 else 0
        confidence_score = average_confidence
        
        stability_score = (duration_score + stability_score_freq + confidence_score) / 3
        
        return {
            'mean_frequency': mean_frequency,
            'frequency_std': frequency_std,
            'duration': duration,
            'sample_count': sample_count,
            'average_confidence': average_confidence,
            'stability_score': stability_score,
            'segments': segment
        }
    
    def _analyze_sa_candidates(self, stable_regions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze stable regions as potential Sa candidates."""
        sa_candidates = []
        
        for region in stable_regions:
            frequency = region['mean_frequency']
            
            # Calculate Sa likelihood based on musical knowledge
            sa_likelihood = self._calculate_sa_likelihood(region, stable_regions)
            
            sa_candidates.append({
                'frequency': frequency,
                'stability_score': region['stability_score'],
                'duration': region['duration'],
                'sample_count': region['sample_count'],
                'confidence': region['average_confidence'],
                'sa_likelihood': sa_likelihood,
                'combined_score': (region['stability_score'] + sa_likelihood) / 2
            })
        
        # Sort by combined score
        sa_candidates.sort(key=lambda x: x['combined_score'], reverse=True)
        
        return sa_candidates
    
    def _calculate_sa_likelihood(self, region: Dict[str, Any], 
                                all_regions: List[Dict[str, Any]]) -> float:
        """Calculate likelihood that a region represents Sa."""
        frequency = region['mean_frequency']
        
        # Factor 1: Sa is often the most stable pitch
        stability_rank = 0
        for other_region in all_regions:
            if other_region['stability_score'] > region['stability_score']:
                stability_rank += 1
        
        stability_factor = 1.0 - (stability_rank / len(all_regions))
        
        # Factor 2: Sa is often among the lower prominent pitches
        frequency_rank = 0
        for other_region in all_regions:
            if (other_region['mean_frequency'] < frequency and 
                other_region['stability_score'] > 0.3):  # Only consider stable regions
                frequency_rank += 1
        
        # Prefer lower frequencies but not the absolute lowest
        if frequency_rank == 0:
            frequency_factor = 0.7  # Lowest frequency gets moderate score
        elif frequency_rank <= 2:
            frequency_factor = 1.0  # 2nd or 3rd lowest gets highest score
        else:
            frequency_factor = max(0.3, 1.0 - (frequency_rank - 2) * 0.2)
        
        # Factor 3: Sa often has longer sustained duration
        max_duration = max(r['duration'] for r in all_regions)
        duration_factor = region['duration'] / max_duration if max_duration > 0 else 0
        
        # Factor 4: Check for harmonic relationships with other regions
        harmonic_factor = self._check_harmonic_relationships(region, all_regions)
        
        # Combine factors
        sa_likelihood = (stability_factor * 0.3 + 
                        frequency_factor * 0.3 + 
                        duration_factor * 0.2 + 
                        harmonic_factor * 0.2)
        
        return sa_likelihood
    
    def _check_harmonic_relationships(self, region: Dict[str, Any], 
                                    all_regions: List[Dict[str, Any]]) -> float:
        """Check for harmonic relationships that support Sa identification."""
        frequency = region['mean_frequency']
        harmonic_score = 0.0
        
        # Look for perfect fifth (Pa) and octave relationships
        for other_region in all_regions:
            other_freq = other_region['mean_frequency']
            
            if other_region == region:
                continue
            
            ratio = other_freq / frequency
            
            # Check for perfect fifth (3:2 ratio, ~702 cents)
            if 1.45 < ratio < 1.55:  # Allow some tolerance
                harmonic_score += 0.5
            
            # Check for octave (2:1 ratio)
            if 1.9 < ratio < 2.1:
                harmonic_score += 0.3
            
            # Check for perfect fourth (4:3 ratio, ~498 cents)
            if 1.3 < ratio < 1.37:
                harmonic_score += 0.2
        
        return min(1.0, harmonic_score)
    
    def _select_best_sa_candidate(self, sa_candidates: List[Dict[str, Any]]) -> Tuple[float, float]:
        """Select the best Sa candidate from the list."""
        if not sa_candidates:
            return 220.0, 0.0  # Default fallback
        
        best_candidate = sa_candidates[0]
        
        # Calculate confidence based on how much better the best candidate is
        if len(sa_candidates) > 1:
            best_score = best_candidate['combined_score']
            second_best_score = sa_candidates[1]['combined_score']
            
            # Higher confidence if there's a clear winner
            score_difference = best_score - second_best_score
            confidence = min(1.0, 0.5 + score_difference)
        else:
            confidence = best_candidate['combined_score']
        
        return best_candidate['frequency'], confidence
    
    def _fallback_sa_estimation(self, confident_pitches: List[Dict[str, Any]]) -> float:
        """Fallback Sa estimation when no stable regions are found."""
        if not confident_pitches:
            return 220.0  # A3 as default
        
        # Use most common frequency
        frequencies = [p['frequency'] for p in confident_pitches]
        
        # Create histogram
        hist, bin_edges = np.histogram(frequencies, bins=50)
        most_common_idx = np.argmax(hist)
        
        estimated_sa = (bin_edges[most_common_idx] + bin_edges[most_common_idx + 1]) / 2
        
        logger.info(f"Fallback Sa estimation: {estimated_sa:.1f} Hz")
        
        return estimated_sa