"""
Data structures for the evaluation and scoring system.

Contains shared data classes used across multiple scoring components.
"""

from dataclasses import dataclass
from typing import List, Optional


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