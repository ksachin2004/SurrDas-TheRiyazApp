"""
Repository layer for Riyaz Tracker.

Provides data access abstraction between the service layer and persistence layer.
Repositories are responsible for:
- Data access patterns
- Query optimization
- Data mapping
- Transaction coordination

Repositories must never:
- Contain business logic (use service layer)
- Handle HTTP requests/responses (use API layer)
- Perform data transformations (use domain layer)
"""

from .audio_repository import AudioRepository
from .base_repository import BaseRepository
from .session_repository import SessionRepository
from .pitch_repository import PitchRepository
from .metrics_repository import (
    SessionMetricsRepository,
    RecordingMetricsRepository,
    DailySummaryRepository,
    RollingAveragesRepository,
    ConsistencyIndicesRepository
)
from .assessment_repository import SubjectiveAssessmentRepository

__all__ = [
    "BaseRepository",
    "SessionRepository",
    "AudioRepository",
    "PitchRepository",
    "SessionMetricsRepository",
    "RecordingMetricsRepository",
    "DailySummaryRepository",
    "RollingAveragesRepository",
    "ConsistencyIndicesRepository",
    "SubjectiveAssessmentRepository",
]