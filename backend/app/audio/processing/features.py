"""
Audio Processing Feature Definitions

Data structures for representing extracted audio features at different levels
of granularity: frame-level, segment-level, and recording-level.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Union
from enum import Enum
import numpy as np


class SegmentType(Enum):
    """Types of audio segments identified during analysis."""
    SUSTAINED_NOTE = "sustained_note"
    MEEND = "meend"
    GAMAK = "gamak"
    ANDOLAN = "andolan"
    SILENCE = "silence"
    BREATH = "breath"
    NOISE = "noise"
    UNCERTAIN = "uncertain"


class OrnamentType(Enum):
    """Types of ornaments detected in vocal performance."""
    NONE = "none"
    MEEND = "meend"
    GAMAK = "gamak"
    ANDOLAN = "andolan"
    KHATKA = "khatka"
    MURKI = "murki"


@dataclass
class FrameLevelFeatures:
    """
    High-resolution features extracted for each analysis frame.
    
    Represents the most granular level of analysis, typically one frame
    every 23ms (hop_length=512 at 22kHz sample rate).
    """
    # Temporal information
    timestamp: float  # seconds from recording start
    frame_duration: float  # typically 0.023s
    
    # Pitch information
    consensus_frequency: float  # Hz, 0 if unvoiced
    consensus_confidence: float  # 0-1
    sa_relative_cents: float  # continuous pitch representation
    
    # Algorithm details
    pyin_frequency: float
    pyin_confidence: float
    yin_frequency: float
    yin_confidence: float
    autocorr_frequency: float
    autocorr_confidence: float
    
    # Quality indicators
    voiced_probability: float  # 0-1
    noise_level: float  # dB
    signal_quality: float  # 0-1
    
    # Musical context
    estimated_swara: Optional[str] = None  # when determinable
    swara_confidence: float = 0.0  # 0-1
    ornament_type: OrnamentType = OrnamentType.NONE
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'timestamp': self.timestamp,
            'frame_duration': self.frame_duration,
            'consensus_frequency': self.consensus_frequency,
            'consensus_confidence': self.consensus_confidence,
            'sa_relative_cents': self.sa_relative_cents,
            'pyin_frequency': self.pyin_frequency,
            'pyin_confidence': self.pyin_confidence,
            'yin_frequency': self.yin_frequency,
            'yin_confidence': self.yin_confidence,
            'autocorr_frequency': self.autocorr_frequency,
            'autocorr_confidence': self.autocorr_confidence,
            'voiced_probability': self.voiced_probability,
            'noise_level': self.noise_level,
            'signal_quality': self.signal_quality,
            'estimated_swara': self.estimated_swara,
            'swara_confidence': self.swara_confidence,
            'ornament_type': self.ornament_type.value
        }


@dataclass
class SegmentLevelFeatures:
    """
    Features extracted for coherent musical segments.
    
    Represents analysis of sustained notes, ornaments, or other
    musically meaningful units.
    """
    # Temporal boundaries
    start_time: float  # seconds
    end_time: float  # seconds
    duration: float  # seconds
    
    # Segment classification
    segment_type: SegmentType
    primary_swara: Optional[str]  # most prominent swara
    swara_stability: float  # 0-1
    
    # Pitch statistics
    mean_pitch_cents: float
    pitch_std_cents: float
    pitch_range_cents: float
    pitch_drift_rate: float  # cents/second
    
    # Quality metrics
    average_confidence: float  # 0-1
    data_completeness: float  # 0-1, fraction of reliable frames
    
    # Ornament characteristics (when applicable)
    ornament_rate: Optional[float] = None  # Hz, for gamak
    ornament_amplitude: Optional[float] = None  # cents, for gamak
    glide_smoothness: Optional[float] = None  # 0-1, for meend
    
    # Additional metadata
    frame_indices: List[int] = field(default_factory=list)  # source frame indices
    confidence_scores: List[float] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'start_time': self.start_time,
            'end_time': self.end_time,
            'duration': self.duration,
            'segment_type': self.segment_type.value,
            'primary_swara': self.primary_swara,
            'swara_stability': self.swara_stability,
            'mean_pitch_cents': self.mean_pitch_cents,
            'pitch_std_cents': self.pitch_std_cents,
            'pitch_range_cents': self.pitch_range_cents,
            'pitch_drift_rate': self.pitch_drift_rate,
            'average_confidence': self.average_confidence,
            'data_completeness': self.data_completeness,
            'ornament_rate': self.ornament_rate,
            'ornament_amplitude': self.ornament_amplitude,
            'glide_smoothness': self.glide_smoothness
        }


@dataclass
class MeendSegment:
    """Specific features for meend (glide) ornaments."""
    start_time: float
    end_time: float
    start_pitch: float  # cents
    end_pitch: float  # cents
    smoothness: float  # R² of linear fit
    rate: float  # cents per second
    duration: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'start_time': self.start_time,
            'end_time': self.end_time,
            'start_pitch': self.start_pitch,
            'end_pitch': self.end_pitch,
            'smoothness': self.smoothness,
            'rate': self.rate,
            'duration': self.duration
        }


@dataclass
class GamakSegment:
    """Specific features for gamak (oscillatory) ornaments."""
    start_time: float
    end_time: float
    center_pitch: float  # cents
    oscillation_rate: float  # Hz
    amplitude: float  # cents, peak-to-peak
    regularity: float  # 0-1, consistency of oscillation
    duration: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'start_time': self.start_time,
            'end_time': self.end_time,
            'center_pitch': self.center_pitch,
            'oscillation_rate': self.oscillation_rate,
            'amplitude': self.amplitude,
            'regularity': self.regularity,
            'duration': self.duration
        }


@dataclass
class BreathAnalysis:
    """Analysis of breath control and endurance patterns."""
    breath_markers: List[float]  # timestamps of detected breaths
    phrase_lengths: List[float]  # duration of each phrase
    average_phrase_length: float
    phrase_length_consistency: float  # 0-1
    longest_phrase: float
    breath_frequency: float  # breaths per minute
    sustain_quality_score: float  # 0-1
    fatigue_indicators: Dict[str, float]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'breath_markers': self.breath_markers,
            'phrase_lengths': self.phrase_lengths,
            'average_phrase_length': self.average_phrase_length,
            'phrase_length_consistency': self.phrase_length_consistency,
            'longest_phrase': self.longest_phrase,
            'breath_frequency': self.breath_frequency,
            'sustain_quality_score': self.sustain_quality_score,
            'fatigue_indicators': self.fatigue_indicators
        }


@dataclass
class RecordingLevelFeatures:
    """
    Aggregate features for an entire recording.
    
    Represents the highest level of analysis, summarizing all
    characteristics of a complete practice recording.
    """
    # Identification
    recording_id: str
    session_id: str
    processing_timestamp: float
    
    # Overall statistics
    total_duration: float  # seconds
    voiced_duration: float  # seconds
    silence_duration: float  # seconds
    
    # Pitch summary
    pitch_range_cents: float  # total range covered
    pitch_range_hz: float  # total range in Hz
    most_stable_pitch: float  # Hz, most frequently sustained
    average_pitch_accuracy: float  # 0-1, deviation from expected swaras
    
    # Ornament summary
    meend_count: int
    gamak_count: int
    average_meend_duration: float  # seconds
    average_gamak_rate: float  # Hz
    
    # Quality summary
    overall_confidence: float  # 0-1
    reliable_data_percentage: float  # 0-1
    noise_level_db: float
    
    # Breath control
    average_phrase_length: float  # seconds
    breath_frequency: float  # breaths per minute
    sustain_quality_score: float  # 0-1
    
    # Fatigue indicators
    pitch_stability_trend: float  # change over time
    phrase_length_trend: float  # change over time
    accuracy_trend: float  # change over time
    
    # Processing metadata
    processing_version: str
    config_hash: str
    processing_time: float  # seconds
    
    # Detailed results (optional, for advanced analysis)
    frame_features: List[FrameLevelFeatures] = field(default_factory=list)
    segment_features: List[SegmentLevelFeatures] = field(default_factory=list)
    meend_segments: List[MeendSegment] = field(default_factory=list)
    gamak_segments: List[GamakSegment] = field(default_factory=list)
    breath_analysis: Optional[BreathAnalysis] = None
    
    def to_dict(self, include_detailed: bool = False) -> Dict[str, Any]:
        """
        Convert to dictionary for serialization.
        
        Args:
            include_detailed: Whether to include frame and segment level details
        """
        result = {
            'recording_id': self.recording_id,
            'session_id': self.session_id,
            'processing_timestamp': self.processing_timestamp,
            'total_duration': self.total_duration,
            'voiced_duration': self.voiced_duration,
            'silence_duration': self.silence_duration,
            'pitch_range_cents': self.pitch_range_cents,
            'pitch_range_hz': self.pitch_range_hz,
            'most_stable_pitch': self.most_stable_pitch,
            'average_pitch_accuracy': self.average_pitch_accuracy,
            'meend_count': self.meend_count,
            'gamak_count': self.gamak_count,
            'average_meend_duration': self.average_meend_duration,
            'average_gamak_rate': self.average_gamak_rate,
            'overall_confidence': self.overall_confidence,
            'reliable_data_percentage': self.reliable_data_percentage,
            'noise_level_db': self.noise_level_db,
            'average_phrase_length': self.average_phrase_length,
            'breath_frequency': self.breath_frequency,
            'sustain_quality_score': self.sustain_quality_score,
            'pitch_stability_trend': self.pitch_stability_trend,
            'phrase_length_trend': self.phrase_length_trend,
            'accuracy_trend': self.accuracy_trend,
            'processing_version': self.processing_version,
            'config_hash': self.config_hash,
            'processing_time': self.processing_time
        }
        
        if include_detailed:
            result.update({
                'frame_features': [f.to_dict() for f in self.frame_features],
                'segment_features': [s.to_dict() for s in self.segment_features],
                'meend_segments': [m.to_dict() for m in self.meend_segments],
                'gamak_segments': [g.to_dict() for g in self.gamak_segments],
                'breath_analysis': self.breath_analysis.to_dict() if self.breath_analysis else None
            })
        
        return result
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """Get key summary statistics for quick overview."""
        return {
            'duration_minutes': self.total_duration / 60,
            'voiced_percentage': (self.voiced_duration / self.total_duration) * 100,
            'pitch_range_semitones': self.pitch_range_cents / 100,
            'ornament_density': (self.meend_count + self.gamak_count) / (self.total_duration / 60),
            'overall_quality': (self.overall_confidence + self.reliable_data_percentage) / 2,
            'breath_control_score': self.sustain_quality_score
        }


@dataclass
class ValidationResults:
    """Results from feature validation and quality control."""
    passed: bool
    confidence_score: float  # 0-1
    issues: List[str]
    warnings: List[str]
    recommendations: List[str]
    
    # Specific validation metrics
    pitch_range_valid: bool
    algorithm_consensus_valid: bool
    musical_continuity_valid: bool
    noise_level_acceptable: bool
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'passed': self.passed,
            'confidence_score': self.confidence_score,
            'issues': self.issues,
            'warnings': self.warnings,
            'recommendations': self.recommendations,
            'pitch_range_valid': self.pitch_range_valid,
            'algorithm_consensus_valid': self.algorithm_consensus_valid,
            'musical_continuity_valid': self.musical_continuity_valid,
            'noise_level_acceptable': self.noise_level_acceptable
        }