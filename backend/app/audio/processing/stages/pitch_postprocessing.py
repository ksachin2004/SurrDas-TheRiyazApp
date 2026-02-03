"""
Pitch Post-processing & Consensus Stage

Fourth stage of the audio processing pipeline. Applies temporal smoothing,
handles unvoiced frames, and produces final consensus pitch estimates.
"""

import numpy as np
from typing import Dict, Any, List
import logging

from ..exceptions import PitchDetectionError

logger = logging.getLogger(__name__)


class PitchPostprocessingStage:
    """
    Pitch post-processing and consensus stage.
    
    Responsibilities:
    - Apply temporal smoothing to reduce isolated errors
    - Handle unvoiced frame interpolation
    - Detect and flag large pitch jumps
    - Apply continuity constraints
    - Produce final consensus pitch contour
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sample_rate = config['target_sample_rate']
        self.hop_length = config['hop_length']
        
        # Smoothing parameters
        self.median_filter_size = config.get('median_filter_size', 5)
        self.max_pitch_jump_cents = config.get('max_pitch_jump', 300)
        self.interpolation_max_gap_ms = config.get('interpolation_max_gap_ms', 100)
        self.interpolation_min_confidence = config.get('interpolation_min_confidence', 0.5)
        
        # Frame timing
        self.frame_duration = self.hop_length / self.sample_rate
        
    def process(self, pitch_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process pitch post-processing and consensus.
        
        Args:
            pitch_data: Raw pitch detection results
            context: Processing context
            
        Returns:
            Dictionary containing post-processed pitch results
            
        Raises:
            PitchDetectionError: If post-processing fails
        """
        logger.info("Starting pitch post-processing")
        
        try:
            consensus_results = pitch_data['consensus_results']
            consensus_frames = consensus_results['consensus_frames']
            
            if not consensus_frames:
                raise PitchDetectionError("No consensus frames to post-process")
            
            # Apply temporal smoothing
            smoothed_frames = self._apply_temporal_smoothing(consensus_frames)
            
            # Handle unvoiced frame interpolation
            interpolated_frames = self._interpolate_unvoiced_frames(smoothed_frames)
            
            # Detect and flag pitch jumps
            jump_flagged_frames = self._detect_pitch_jumps(interpolated_frames)
            
            # Apply continuity constraints
            final_frames = self._apply_continuity_constraints(jump_flagged_frames)
            
            # Compute post-processing statistics
            postprocessing_stats = self._compute_postprocessing_statistics(
                consensus_frames, final_frames
            )
            
            # Prepare output
            output = {
                'consensus_frames': final_frames,
                'original_frames': consensus_frames,
                'postprocessing_statistics': postprocessing_stats,
                'processing_metadata': {
                    'smoothing_applied': True,
                    'interpolation_applied': True,
                    'jump_detection_applied': True,
                    'continuity_constraints_applied': True,
                    'parameters': self._get_processing_parameters()
                }
            }
            
            self._log_postprocessing_results(output)
            
            return output
            
        except Exception as e:
            logger.error(f"Pitch post-processing failed: {e}")
            raise PitchDetectionError(f"Pitch post-processing failed: {e}") from e
    
    def _apply_temporal_smoothing(self, frames: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Apply temporal smoothing to reduce isolated pitch errors.
        
        Args:
            frames: List of consensus frames
            
        Returns:
            List of smoothed frames
        """
        if len(frames) < self.median_filter_size:
            return frames
        
        smoothed_frames = [frame.copy() for frame in frames]
        
        # Extract frequency and confidence arrays
        frequencies = np.array([f['consensus_frequency'] for f in frames])
        confidences = np.array([f['consensus_confidence'] for f in frames])
        
        # Apply median filter to frequencies
        half_window = self.median_filter_size // 2
        
        for i in range(half_window, len(frames) - half_window):
            window_start = i - half_window
            window_end = i + half_window + 1
            
            window_freqs = frequencies[window_start:window_end]
            window_confs = confidences[window_start:window_end]
            
            # Only smooth if current frame has low confidence
            if confidences[i] < 0.5:
                # Get voiced frequencies in window
                voiced_mask = window_freqs > 0
                voiced_freqs = window_freqs[voiced_mask]
                voiced_confs = window_confs[voiced_mask]
                
                if len(voiced_freqs) >= 3:  # Need at least 3 voiced frames
                    # Use median frequency
                    median_freq = np.median(voiced_freqs)
                    avg_conf = np.mean(voiced_confs)
                    
                    # Update frame
                    smoothed_frames[i]['consensus_frequency'] = median_freq
                    smoothed_frames[i]['consensus_confidence'] = min(0.7, avg_conf)
                    smoothed_frames[i]['smoothing_applied'] = True
                else:
                    smoothed_frames[i]['smoothing_applied'] = False
            else:
                smoothed_frames[i]['smoothing_applied'] = False
        
        smoothed_count = sum(1 for f in smoothed_frames if f.get('smoothing_applied', False))
        logger.debug(f"Applied temporal smoothing to {smoothed_count} frames")
        
        return smoothed_frames
    
    def _interpolate_unvoiced_frames(self, frames: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Interpolate across brief unvoiced gaps.
        
        Args:
            frames: List of smoothed frames
            
        Returns:
            List of frames with interpolation applied
        """
        interpolated_frames = [frame.copy() for frame in frames]
        
        max_gap_frames = int(self.interpolation_max_gap_ms / 1000 / self.frame_duration)
        
        i = 0
        interpolated_count = 0
        
        while i < len(frames):
            frame = frames[i]
            
            # Look for start of unvoiced gap
            if (frame['consensus_frequency'] == 0 or 
                frame['consensus_confidence'] < self.interpolation_min_confidence):
                
                # Find end of gap
                gap_start = i
                gap_end = i
                
                while (gap_end < len(frames) and 
                       (frames[gap_end]['consensus_frequency'] == 0 or
                        frames[gap_end]['consensus_confidence'] < self.interpolation_min_confidence)):
                    gap_end += 1
                
                gap_length = gap_end - gap_start
                
                # Interpolate if gap is short enough and flanked by confident frames
                if (gap_length <= max_gap_frames and 
                    gap_start > 0 and gap_end < len(frames)):
                    
                    prev_frame = frames[gap_start - 1]
                    next_frame = frames[gap_end]
                    
                    if (prev_frame['consensus_frequency'] > 0 and
                        next_frame['consensus_frequency'] > 0 and
                        prev_frame['consensus_confidence'] >= self.interpolation_min_confidence and
                        next_frame['consensus_confidence'] >= self.interpolation_min_confidence):
                        
                        # Linear interpolation
                        start_freq = prev_frame['consensus_frequency']
                        end_freq = next_frame['consensus_frequency']
                        
                        for j in range(gap_start, gap_end):
                            alpha = (j - gap_start + 1) / (gap_length + 1)
                            interp_freq = start_freq * (1 - alpha) + end_freq * alpha
                            interp_conf = 0.4  # Moderate confidence for interpolated values
                            
                            interpolated_frames[j]['consensus_frequency'] = interp_freq
                            interpolated_frames[j]['consensus_confidence'] = interp_conf
                            interpolated_frames[j]['interpolated'] = True
                            interpolated_count += 1
                
                i = gap_end
            else:
                interpolated_frames[i]['interpolated'] = False
                i += 1
        
        logger.debug(f"Interpolated {interpolated_count} frames across unvoiced gaps")
        
        return interpolated_frames
    
    def _detect_pitch_jumps(self, frames: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Detect and flag large pitch jumps that might be errors.
        
        Args:
            frames: List of interpolated frames
            
        Returns:
            List of frames with jump detection flags
        """
        jump_flagged_frames = [frame.copy() for frame in frames]
        
        jump_count = 0
        
        for i in range(1, len(frames)):
            prev_frame = frames[i-1]
            curr_frame = frames[i]
            
            prev_freq = prev_frame['consensus_frequency']
            curr_freq = curr_frame['consensus_frequency']
            
            # Initialize jump detection fields
            jump_flagged_frames[i]['pitch_jump_detected'] = False
            jump_flagged_frames[i]['pitch_jump_cents'] = 0.0
            
            if prev_freq > 0 and curr_freq > 0:
                # Calculate pitch jump in cents
                pitch_jump_cents = 1200 * np.log2(curr_freq / prev_freq)
                jump_flagged_frames[i]['pitch_jump_cents'] = pitch_jump_cents
                
                # Flag if jump exceeds threshold
                if abs(pitch_jump_cents) > self.max_pitch_jump_cents:
                    jump_flagged_frames[i]['pitch_jump_detected'] = True
                    
                    # Reduce confidence for large jumps
                    original_conf = jump_flagged_frames[i]['consensus_confidence']
                    jump_penalty = min(0.5, abs(pitch_jump_cents) / self.max_pitch_jump_cents / 2)
                    jump_flagged_frames[i]['consensus_confidence'] = max(0.1, original_conf - jump_penalty)
                    
                    jump_count += 1
        
        logger.debug(f"Detected {jump_count} large pitch jumps (>{self.max_pitch_jump_cents} cents)")
        
        return jump_flagged_frames
    
    def _apply_continuity_constraints(self, frames: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Apply musical continuity constraints to the pitch contour.
        
        Args:
            frames: List of jump-flagged frames
            
        Returns:
            List of frames with continuity constraints applied
        """
        constrained_frames = [frame.copy() for frame in frames]
        
        # For now, this is a placeholder for more sophisticated continuity constraints
        # In a full implementation, this would:
        # 1. Use musical knowledge about typical pitch movements
        # 2. Apply phrase-level constraints
        # 3. Consider raga-specific melodic patterns
        # 4. Handle octave disambiguation
        
        corrections_applied = 0
        
        for i in range(1, len(frames) - 1):
            frame = constrained_frames[i]
            
            # If frame has low confidence and large jump, try to correct
            if (frame.get('pitch_jump_detected', False) and 
                frame['consensus_confidence'] < 0.3):
                
                prev_frame = constrained_frames[i-1]
                next_frame = constrained_frames[i+1]
                
                # If neighboring frames are confident and similar, interpolate
                if (prev_frame['consensus_frequency'] > 0 and
                    next_frame['consensus_frequency'] > 0 and
                    prev_frame['consensus_confidence'] > 0.5 and
                    next_frame['consensus_confidence'] > 0.5):
                    
                    # Check if neighbors are reasonably close
                    neighbor_ratio = next_frame['consensus_frequency'] / prev_frame['consensus_frequency']
                    neighbor_cents = abs(1200 * np.log2(neighbor_ratio))
                    
                    if neighbor_cents < self.max_pitch_jump_cents:
                        # Interpolate between neighbors
                        corrected_freq = np.sqrt(prev_frame['consensus_frequency'] * 
                                               next_frame['consensus_frequency'])
                        
                        constrained_frames[i]['consensus_frequency'] = corrected_freq
                        constrained_frames[i]['consensus_confidence'] = 0.4
                        constrained_frames[i]['continuity_correction_applied'] = True
                        corrections_applied += 1
                    else:
                        constrained_frames[i]['continuity_correction_applied'] = False
                else:
                    constrained_frames[i]['continuity_correction_applied'] = False
            else:
                constrained_frames[i]['continuity_correction_applied'] = False
        
        logger.debug(f"Applied continuity corrections to {corrections_applied} frames")
        
        return constrained_frames
    
    def _compute_postprocessing_statistics(self, original_frames: List[Dict[str, Any]], 
                                         final_frames: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Compute statistics about the post-processing operations.
        
        Args:
            original_frames: Original consensus frames
            final_frames: Final post-processed frames
            
        Returns:
            Dictionary containing post-processing statistics
        """
        if not original_frames or not final_frames:
            return {}
        
        # Count various operations
        smoothed_count = sum(1 for f in final_frames if f.get('smoothing_applied', False))
        interpolated_count = sum(1 for f in final_frames if f.get('interpolated', False))
        jump_detected_count = sum(1 for f in final_frames if f.get('pitch_jump_detected', False))
        continuity_corrected_count = sum(1 for f in final_frames if f.get('continuity_correction_applied', False))
        
        # Compare confidence distributions
        original_confidences = [f['consensus_confidence'] for f in original_frames]
        final_confidences = [f['consensus_confidence'] for f in final_frames]
        
        # Compare voiced frame counts
        original_voiced = sum(1 for f in original_frames if f['consensus_frequency'] > 0)
        final_voiced = sum(1 for f in final_frames if f['consensus_frequency'] > 0)
        
        statistics = {
            'total_frames': len(final_frames),
            'smoothed_frames': smoothed_count,
            'interpolated_frames': interpolated_count,
            'pitch_jumps_detected': jump_detected_count,
            'continuity_corrections': continuity_corrected_count,
            'original_voiced_frames': original_voiced,
            'final_voiced_frames': final_voiced,
            'voiced_frames_added': final_voiced - original_voiced,
            'original_avg_confidence': np.mean(original_confidences),
            'final_avg_confidence': np.mean(final_confidences),
            'confidence_improvement': np.mean(final_confidences) - np.mean(original_confidences)
        }
        
        return statistics
    
    def _get_processing_parameters(self) -> Dict[str, Any]:
        """Get current processing parameters for metadata."""
        return {
            'median_filter_size': self.median_filter_size,
            'max_pitch_jump_cents': self.max_pitch_jump_cents,
            'interpolation_max_gap_ms': self.interpolation_max_gap_ms,
            'interpolation_min_confidence': self.interpolation_min_confidence,
            'frame_duration_ms': self.frame_duration * 1000
        }
    
    def _log_postprocessing_results(self, output: Dict[str, Any]) -> None:
        """Log post-processing results for monitoring."""
        
        stats = output['postprocessing_statistics']
        
        logger.info("Pitch post-processing completed:")
        logger.info(f"  Total frames: {stats['total_frames']}")
        logger.info(f"  Smoothed frames: {stats['smoothed_frames']}")
        logger.info(f"  Interpolated frames: {stats['interpolated_frames']}")
        logger.info(f"  Pitch jumps detected: {stats['pitch_jumps_detected']}")
        logger.info(f"  Continuity corrections: {stats['continuity_corrections']}")
        logger.info(f"  Voiced frames: {stats['original_voiced_frames']} → {stats['final_voiced_frames']}")
        logger.info(f"  Average confidence: {stats['original_avg_confidence']:.3f} → {stats['final_avg_confidence']:.3f}")
        
        if stats['confidence_improvement'] > 0:
            logger.info(f"  Confidence improved by {stats['confidence_improvement']:.3f}")
        elif stats['confidence_improvement'] < 0:
            logger.info(f"  Confidence decreased by {abs(stats['confidence_improvement']):.3f}")