"""
Base classes and interfaces for scoring components.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np


@dataclass
class ScoreComponent:
    """
    Individual score component with confidence and metadata.
    """
    name: str
    value: float  # 0.0 to 1.0
    confidence: float  # 0.0 to 1.0
    weight: float  # Relative importance
    metadata: Dict[str, any]


@dataclass
class ConfidenceInterval:
    """
    Confidence interval for a score.
    """
    lower_bound: float
    upper_bound: float
    confidence_level: float  # e.g., 0.95 for 95% confidence


@dataclass
class ScoreResult:
    """
    Complete scoring result with components and confidence.
    """
    overall_score: float
    confidence_interval: ConfidenceInterval
    components: List[ScoreComponent]
    aggregation_method: str
    computation_metadata: Dict[str, any]


class BaseScorer(ABC):
    """
    Abstract base class for all scoring components.
    
    Defines the interface for computing scores with confidence
    propagation and metadata tracking.
    """
    
    def __init__(self, name: str, version: str = "1.0.0"):
        """
        Initialize scorer.
        
        Args:
            name: Scorer name
            version: Scorer version for reproducibility
        """
        self.name = name
        self.version = version
    
    @abstractmethod
    def compute_score(self, data: Dict[str, any]) -> ScoreComponent:
        """
        Compute score for given data.
        
        Args:
            data: Input data for scoring
            
        Returns:
            Score component with confidence and metadata
        """
        pass
    
    @abstractmethod
    def get_scorer_info(self) -> Dict[str, any]:
        """
        Get scorer information and parameters.
        
        Returns:
            Dictionary with scorer metadata
        """
        pass
    
    def _validate_score(self, score: float) -> float:
        """
        Validate and clamp score to valid range.
        
        Args:
            score: Raw score value
            
        Returns:
            Validated score between 0.0 and 1.0
        """
        return max(0.0, min(1.0, score))
    
    def _validate_confidence(self, confidence: float) -> float:
        """
        Validate and clamp confidence to valid range.
        
        Args:
            confidence: Raw confidence value
            
        Returns:
            Validated confidence between 0.0 and 1.0
        """
        return max(0.0, min(1.0, confidence))


class ScoreAggregator:
    """
    Aggregates multiple score components into overall scores.
    
    Implements various aggregation strategies with proper confidence
    propagation and uncertainty handling.
    """
    
    def __init__(self):
        """Initialize score aggregator."""
        self.aggregation_methods = {
            'weighted_average': self._weighted_average,
            'geometric_mean': self._geometric_mean,
            'harmonic_mean': self._harmonic_mean,
            'minimum': self._minimum_score,
            'confidence_weighted': self._confidence_weighted
        }
    
    def aggregate_scores(
        self, 
        components: List[ScoreComponent],
        method: str = 'confidence_weighted'
    ) -> ScoreResult:
        """
        Aggregate score components into overall score.
        
        Args:
            components: List of score components
            method: Aggregation method to use
            
        Returns:
            Aggregated score result with confidence interval
        """
        if not components:
            raise ValueError("No score components provided")
        
        if method not in self.aggregation_methods:
            raise ValueError(f"Unknown aggregation method: {method}")
        
        # Compute aggregated score
        overall_score, aggregation_metadata = self.aggregation_methods[method](components)
        
        # Compute confidence interval
        confidence_interval = self._compute_confidence_interval(components, overall_score)
        
        return ScoreResult(
            overall_score=overall_score,
            confidence_interval=confidence_interval,
            components=components,
            aggregation_method=method,
            computation_metadata=aggregation_metadata
        )
    
    def _weighted_average(
        self, 
        components: List[ScoreComponent]
    ) -> Tuple[float, Dict[str, any]]:
        """
        Weighted average aggregation.
        
        Args:
            components: Score components
            
        Returns:
            Tuple of (aggregated_score, metadata)
        """
        total_weight = sum(comp.weight for comp in components)
        if total_weight == 0:
            return 0.0, {'error': 'Total weight is zero'}
        
        weighted_sum = sum(comp.value * comp.weight for comp in components)
        score = weighted_sum / total_weight
        
        metadata = {
            'total_weight': total_weight,
            'component_count': len(components),
            'weights': [comp.weight for comp in components]
        }
        
        return score, metadata
    
    def _geometric_mean(
        self, 
        components: List[ScoreComponent]
    ) -> Tuple[float, Dict[str, any]]:
        """
        Geometric mean aggregation.
        
        Args:
            components: Score components
            
        Returns:
            Tuple of (aggregated_score, metadata)
        """
        # Handle zero values by adding small epsilon
        epsilon = 1e-10
        values = [max(comp.value, epsilon) for comp in components]
        
        geometric_mean = np.prod(values) ** (1.0 / len(values))
        
        metadata = {
            'component_count': len(components),
            'epsilon_used': epsilon,
            'original_zeros': sum(1 for comp in components if comp.value == 0)
        }
        
        return float(geometric_mean), metadata
    
    def _harmonic_mean(
        self, 
        components: List[ScoreComponent]
    ) -> Tuple[float, Dict[str, any]]:
        """
        Harmonic mean aggregation.
        
        Args:
            components: Score components
            
        Returns:
            Tuple of (aggregated_score, metadata)
        """
        # Handle zero values
        epsilon = 1e-10
        values = [max(comp.value, epsilon) for comp in components]
        
        harmonic_mean = len(values) / sum(1.0 / val for val in values)
        
        metadata = {
            'component_count': len(components),
            'epsilon_used': epsilon,
            'original_zeros': sum(1 for comp in components if comp.value == 0)
        }
        
        return float(harmonic_mean), metadata
    
    def _minimum_score(
        self, 
        components: List[ScoreComponent]
    ) -> Tuple[float, Dict[str, any]]:
        """
        Minimum score aggregation (weakest link).
        
        Args:
            components: Score components
            
        Returns:
            Tuple of (aggregated_score, metadata)
        """
        min_score = min(comp.value for comp in components)
        min_component = min(components, key=lambda c: c.value)
        
        metadata = {
            'minimum_component': min_component.name,
            'component_count': len(components)
        }
        
        return min_score, metadata
    
    def _confidence_weighted(
        self, 
        components: List[ScoreComponent]
    ) -> Tuple[float, Dict[str, any]]:
        """
        Confidence-weighted aggregation.
        
        Args:
            components: Score components
            
        Returns:
            Tuple of (aggregated_score, metadata)
        """
        # Weight by both component weight and confidence
        total_weight = 0.0
        weighted_sum = 0.0
        
        for comp in components:
            effective_weight = comp.weight * comp.confidence
            total_weight += effective_weight
            weighted_sum += comp.value * effective_weight
        
        if total_weight == 0:
            return 0.0, {'error': 'Total effective weight is zero'}
        
        score = weighted_sum / total_weight
        
        metadata = {
            'total_effective_weight': total_weight,
            'component_count': len(components),
            'confidence_weights': [comp.weight * comp.confidence for comp in components]
        }
        
        return score, metadata
    
    def _compute_confidence_interval(
        self, 
        components: List[ScoreComponent],
        overall_score: float
    ) -> ConfidenceInterval:
        """
        Compute confidence interval for aggregated score.
        
        Args:
            components: Score components
            overall_score: Aggregated score
            
        Returns:
            Confidence interval for the score
        """
        if not components:
            return ConfidenceInterval(0.0, 0.0, 0.0)
        
        # Simple confidence interval based on component confidences
        # More sophisticated methods would use statistical models
        
        mean_confidence = np.mean([comp.confidence for comp in components])
        confidence_std = np.std([comp.confidence for comp in components])
        
        # Estimate uncertainty based on confidence spread
        uncertainty = confidence_std * 0.5  # Heuristic factor
        
        lower_bound = max(0.0, overall_score - uncertainty)
        upper_bound = min(1.0, overall_score + uncertainty)
        
        return ConfidenceInterval(
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            confidence_level=mean_confidence
        )