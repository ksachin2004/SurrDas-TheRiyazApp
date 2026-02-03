"""
Core enumerations used across the application.

Defines common enums to avoid circular imports between models and schemas.
"""

from enum import Enum


class PracticeType(str, Enum):
    """Enumeration of practice types."""
    AKAR = "akar"
    ALANKAR = "alankar"
    BANDISH = "bandish"
    FREE = "free"
    ALAP = "alap"
    TAAN = "taan"
    SARGAM = "sargam"


class Mood(str, Enum):
    """Enumeration of practice mood states."""
    FOCUSED = "focused"
    RELAXED = "relaxed"
    ENERGETIC = "energetic"
    CONTEMPLATIVE = "contemplative"
    EXPERIMENTAL = "experimental"
    TIRED = "tired"
    DISTRACTED = "distracted"


class RecordingSource(str, Enum):
    """Enumeration of audio recording sources."""
    MICROPHONE = "microphone"
    IMPORT = "import"


class SegmentType(str, Enum):
    """Enumeration of recording segment types."""
    WARMUP = "warmup"
    MAIN_PRACTICE = "main_practice"
    COOLDOWN = "cooldown"
    EXPERIMENT = "experiment"


class SaptakRange(str, Enum):
    """Enumeration of saptak (octave) ranges."""
    MANDRA = "mandra"
    MADHYA = "madhya"
    TAAR = "taar"
    MIXED = "mixed"


class TimeOfDay(str, Enum):
    """Enumeration of practice time periods."""
    EARLY_MORNING = "early_morning"
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    NIGHT = "night"


class PhysicalState(str, Enum):
    """Enumeration of physical states during practice."""
    FRESH = "fresh"
    NORMAL = "normal"
    TIRED = "tired"
    UNWELL = "unwell"


class VocalCondition(str, Enum):
    """Enumeration of vocal condition assessments."""
    EXCELLENT = "excellent"
    GOOD = "good"
    AVERAGE = "average"
    POOR = "poor"
    STRAINED = "strained"


class ProcessingStatus(str, Enum):
    """Enumeration of processing status for audio files."""
    RAW = "raw"
    PROCESSED = "processed"
    ARCHIVED = "archived"