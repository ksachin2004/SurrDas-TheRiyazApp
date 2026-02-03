"""
Base classes and interfaces for pitch detection algorithms.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np


@dataclass
class PitchEstimate:
    """
    Single pitch estimate with confidence and metadata.
    
    Represents a pitch estimate at a specific time with associated
    confidence and processing metadata.
    """
    frequency_hz: float
    confidence: float  # 0.0 to 1.0
    timestamp_seconds: float
    algorithm: str
    metadata: Dict[str, any]


@dataclass
class PitchDetectionResult:
    """
    Result from pitch detection algorithm.
    
    Contains pitch estimates, quality metrics, and processing metadata
    for a complete audio segment.
    """
    estimates: List[PitchEstimate]
    sample_rate: int
    hop_size: int
    window_size: int
    algorithm_version: str
    processing_metadata: Dict[str, any]
    quality_metrics: Dict[str, float]


class PitchDetectionAlgorithm(ABC):
    """
    Abstract base class for pitch detection algorithms.
    
    Defines the interface that all pitch detection algorithms must implement
    to ensure consistent behavior and swappability.
    """
    
    def __init__(self, sample_rate: int, hop_size: int = 512, **kwargs):
        """
        Initialize pitch detection algorithm.
        
        Args:
            sample_rate: Audio sample rate in Hz
            hop_size: Hop size in samples for frame-based processing
            **kwargs: Algorithm-specific parameters
        """
        self.sample_rate = sample_rate
        self.hop_size = hop_size
        self.algorithm_name = self.__class__.__name__
        self.version = "1.0.0"
        self.parameters = kwargs
    
    @abstractmethod
    def detect_pitch(self, audio: np.ndarray) -> PitchDetectionResult:
        """
        Detect pitch in audio signal.
        
        Args:
            audio: Audio signal as numpy array (mono, float32)
            
        Returns:
            Pitch detection result with estimates and metadata
        """
        pass
    
    @abstractmethod
    def get_algorithm_info(self) -> Dict[str, any]:
        """
        Get algorithm information and parameters.
        
        Returns:
            Dictionary with algorithm metadata
        """
        pass
    
    def _calculate_timestamps(self, num_frames: int) -> np.ndarray:
        """
        Calculate timestamps for pitch estimates.
        
        Args:
            num_frames: Number of analysis frames
            
        Returns:
            Array of timestamps in seconds
        """
        return np.arange(num_frames) * self.hop_size / self.sample_rate
    
    def _validate_audio(self, audio: np.ndarray) -> None:
        """
        Validate input audio signal.
        
        Args:
            audio: Audio signal to validate
            
        Raises:
            ValueError: If audio is invalid
        """
        if audio.ndim != 1:
            raise ValueError("Audio must be mono (1D array)")
        
        if len(audio) < self.hop_size:
            raise ValueError(f"Audio too short (minimum {self.hop_size} samples)")
        
        if not np.isfinite(audio).all():
            raise ValueError("Audio contains non-finite values")


class PitchConsensusEngine:
    """
    Consensus engine for combining multiple pitch detection algorithms.
    
    Implements strategies for combining pitch estimates from multiple
    algorithms to improve robustness and accuracy.
    """
    
    def __init__(self, algorithms: List[PitchDetectionAlgorithm]):
        """
        Initialize consensus engine.
        
        Args:
            algorithms: List of pitch detection algorithms to use
        """
        self.algorithms = algorithms
        self.consensus_strategies = {
            'weighted_average': self._weighted_average_consensus,
            'majority_vote': self._majority_vote_consensus,
            'confidence_based': self._confidence_based_consensus
        }
    
    def detect_pitch_consensus(
        self, 
        audio: np.ndarray, 
        strategy: str = 'confidence_based'
    ) -> PitchDetectionResult:
        """
        Detect pitch using consensus of multiple algorithms.
        
        Args:
            audio: Audio signal as numpy array
            strategy: Consensus strategy to use
            
        Returns:
            Consensus pitch detection result
        """
        if strategy not in self.consensus_strategies:
            raise ValueError(f"Unknown consensus strategy: {strategy}")
        
        # Run all algorithms
        algorithm_results = []
        for algorithm in self.algorithms:
            try:
                result = algorithm.detect_pitch(audio)
                algorithm_results.append(result)
            except Exception as e:
                # Log error but continue with other algorithms
                print(f"Algorithm {algorithm.algorithm_name} failed: {e}")
                continue
        
        if not algorithm_results:
            raise RuntimeError("All pitch detection algorithms failed")
        
        # Apply consensus strategy
        consensus_result = self.consensus_strategies[strategy](algorithm_results)
        
        return consensus_result
    
    def _weighted_average_consensus(
        self, 
        results: List[PitchDetectionResult]
    ) -> PitchDetectionResult:
        """
        Weighted average consensus strategy.
        
        Args:
            results: Results from individual algorithms
            
        Returns:
            Consensus result using weighted averaging
        """
        # Implementation would combine estimates using weighted averaging
        # based on individual algorithm confidence scores
        pass
    
    def _majority_vote_consensus(
        self, 
        results: List[PitchDetectionResult]
    ) -> PitchDetectionResult:
        """
        Majority vote consensus strategy.
        
        Args:
            results: Results from individual algorithms
            
        Returns:
            Consensus result using majority voting
        """
        # Implementation would use majority voting among algorithms
        # for each time frame
        pass
    
    def _confidence_based_consensus(
        self, 
        results: List[PitchDetectionResult]
    ) -> PitchDetectionResult:
        """
        Confidence-based consensus strategy.
        
        Args:
            results: Results from individual algorithms
            
        Returns:
            Consensus result based on confidence scores
        """
        # Implementation would select estimates based on highest
        # confidence scores at each time frame
        pass