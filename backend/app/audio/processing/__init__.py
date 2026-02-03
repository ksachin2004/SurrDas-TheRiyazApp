"""
Audio Processing & Feature Extraction Module

This module implements the complete audio processing pipeline for Riyaz Tracker,
converting raw vocal recordings into musically meaningful features for Indian
classical music analysis.

The pipeline follows the design principles:
- Immutable Ground Truth: Audio recordings are never modified
- Accuracy Over Speed: Analysis correctness takes precedence
- Algorithmic Transparency: Explainable algorithms over black-box ML
- Non-Western Musical Assumptions: Embraces continuous pitch and microtonal accuracy
"""

from .pipeline import AudioProcessingPipeline
from .stages import (
    AudioIngestionStage,
    PreprocessingStage,
    PitchDetectionStage,
    PitchPostprocessingStage,
    SaRelativeMappingStage,
    FeatureExtractionStage,
    ValidationStage
)
from .features import (
    FrameLevelFeatures,
    SegmentLevelFeatures,
    RecordingLevelFeatures
)
from .algorithms import (
    PyinPitchDetector,
    YinPitchDetector,
    AutocorrelationPitchDetector,
    ConsensusAlgorithm
)

__all__ = [
    'AudioProcessingPipeline',
    'AudioIngestionStage',
    'PreprocessingStage', 
    'PitchDetectionStage',
    'PitchPostprocessingStage',
    'SaRelativeMappingStage',
    'FeatureExtractionStage',
    'ValidationStage',
    'FrameLevelFeatures',
    'SegmentLevelFeatures',
    'RecordingLevelFeatures',
    'PyinPitchDetector',
    'YinPitchDetector',
    'AutocorrelationPitchDetector',
    'ConsensusAlgorithm'
]