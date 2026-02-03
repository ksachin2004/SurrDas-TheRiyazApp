"""
Audio Processing Exceptions

Custom exception classes for the audio processing pipeline.
"""


class AudioProcessingError(Exception):
    """Base exception for audio processing errors."""
    pass


class AudioIngestionError(AudioProcessingError):
    """Raised when audio file cannot be loaded or validated."""
    pass


class PreprocessingError(AudioProcessingError):
    """Raised when audio preprocessing fails."""
    pass


class PitchDetectionError(AudioProcessingError):
    """Raised when pitch detection algorithms fail."""
    pass


class FeatureExtractionError(AudioProcessingError):
    """Raised when feature extraction fails."""
    pass


class ValidationError(AudioProcessingError):
    """Raised when validation checks fail."""
    pass


class ConfigurationError(AudioProcessingError):
    """Raised when pipeline configuration is invalid."""
    pass


class InsufficientDataError(AudioProcessingError):
    """Raised when there's insufficient data for reliable analysis."""
    pass


class UnsupportedFormatError(AudioIngestionError):
    """Raised when audio format is not supported."""
    pass


class CorruptedAudioError(AudioIngestionError):
    """Raised when audio file is corrupted or unreadable."""
    pass


class NoiseError(AudioProcessingError):
    """Raised when audio has excessive noise that prevents analysis."""
    pass


class PitchRangeError(PitchDetectionError):
    """Raised when detected pitch is outside expected vocal range."""
    pass


class AlgorithmConsensusError(PitchDetectionError):
    """Raised when pitch detection algorithms cannot reach consensus."""
    pass


class SaCalibrationError(AudioProcessingError):
    """Raised when Sa reference frequency cannot be determined."""
    pass


class OrnamentDetectionError(FeatureExtractionError):
    """Raised when ornament detection fails."""
    pass


class MusicalValidationError(ValidationError):
    """Raised when musical validation checks fail."""
    pass