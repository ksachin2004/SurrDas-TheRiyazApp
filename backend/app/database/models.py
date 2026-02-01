"""
SQLAlchemy models for Riyaz Tracker database.

Defines the core data models for sessions, user profile, and raga reference data.
Models follow the data design specification with proper relationships and constraints.
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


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


class UserProfile(Base):
    """
    User profile for single-user system.
    
    Stores user-specific settings, vocal characteristics, and preferences.
    """
    __tablename__ = "user_profile"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Vocal characteristics
    comfortable_lower_bound_hz: Mapped[Optional[float]] = mapped_column(Float)
    comfortable_upper_bound_hz: Mapped[Optional[float]] = mapped_column(Float)
    default_sa_frequency_hz: Mapped[float] = mapped_column(Float, default=220.0)
    
    # Practice preferences
    typical_session_duration_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    preferred_practice_time: Mapped[Optional[str]] = mapped_column(String(20))
    
    # System settings
    confidence_threshold: Mapped[float] = mapped_column(Float, default=0.6)
    enable_fatigue_detection: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class RagaReference(Base):
    """
    Reference data for ragas.
    
    Stores traditional raga characteristics for analysis context.
    """
    __tablename__ = "raga_reference"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    
    # Raga characteristics
    aroha_swaras: Mapped[str] = mapped_column(String(50), nullable=False)
    avaroha_swaras: Mapped[str] = mapped_column(String(50), nullable=False)
    vadi: Mapped[str] = mapped_column(String(10), nullable=False)
    samvadi: Mapped[str] = mapped_column(String(10), nullable=False)
    varjya_swaras: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Context information
    time_of_day: Mapped[Optional[str]] = mapped_column(String(20))
    mood_character: Mapped[Optional[str]] = mapped_column(String(30))
    typical_tempo_range_min: Mapped[Optional[int]] = mapped_column(Integer)
    typical_tempo_range_max: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Metadata
    description: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class RecordingSource(str, Enum):
    """Enumeration of audio recording sources."""
    MICROPHONE = "microphone"
    IMPORT = "import"


class AudioRecording(Base):
    """
    Audio recording associated with a riyaz session.
    
    Represents immutable audio files with metadata and validation.
    """
    __tablename__ = "audio_recordings"
    
    # Primary identification
    recording_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    
    # File information
    file_path: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Audio format metadata
    sample_rate: Mapped[int] = mapped_column(Integer, nullable=False)
    channels: Mapped[int] = mapped_column(Integer, nullable=False)
    bit_depth: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Recording context
    recording_source: Mapped[RecordingSource] = mapped_column(String(20), nullable=False)
    raga_context: Mapped[Optional[str]] = mapped_column(String(50))
    take_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    
    # File integrity
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum: Mapped[Optional[str]] = mapped_column(String(64))
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    def __repr__(self) -> str:
        return (
            f"<AudioRecording(recording_id={self.recording_id}, "
            f"session_id={self.session_id}, take={self.take_number}, "
            f"duration={self.duration_seconds}s)>"
        )


class RiyazSession(Base):
    """
    Core model for riyaz practice sessions.
    
    Represents one complete practice session with metadata and context.
    """
    __tablename__ = "riyaz_sessions"
    
    # Primary identification
    session_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    
    # Temporal information
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Musical context
    raga: Mapped[str] = mapped_column(String(50), nullable=False)
    practice_type: Mapped[PracticeType] = mapped_column(String(20), nullable=False)
    reference_sa_hz: Mapped[Optional[float]] = mapped_column(Float)
    
    # Self-assessment (1-5 scale)
    self_assessed_quality: Mapped[int] = mapped_column(Integer, nullable=False)
    fatigue_level: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Context and mood
    mood: Mapped[Optional[Mood]] = mapped_column(String(20))
    practice_location: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Notes and observations
    notes: Mapped[Optional[str]] = mapped_column(Text)
    goals_for_session: Mapped[Optional[str]] = mapped_column(Text)
    achievements_noted: Mapped[Optional[str]] = mapped_column(Text)
    challenges_faced: Mapped[Optional[str]] = mapped_column(Text)
    
    # Technical metadata
    audio_file_path: Mapped[Optional[str]] = mapped_column(String(500))
    audio_quality_score: Mapped[Optional[float]] = mapped_column(Float)
    
    # Analysis status
    analysis_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    analysis_version: Mapped[Optional[str]] = mapped_column(String(20))
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    
    def __repr__(self) -> str:
        return (
            f"<RiyazSession(session_id={self.session_id}, "
            f"date={self.date.date()}, raga={self.raga}, "
            f"duration={self.duration_minutes}min)>"
        )