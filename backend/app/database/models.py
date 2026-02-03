"""
SQLAlchemy models for Riyaz Tracker database.

Defines the comprehensive data models for sessions, audio recordings, musical features,
metrics, and analytics following the data design specification.
Models support offline-first operation with proper relationships and constraints.
"""

import uuid
from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Date,
    Float,
    Integer,
    String,
    Text,
    JSON,
    LargeBinary,
    ForeignKey,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Import enums as strings to avoid circular references during schema generation
# from ..core.enums import (
#     PracticeType, Mood, RecordingSource, SegmentType, SaptakRange, 
#     TimeOfDay, PhysicalState, VocalCondition, ProcessingStatus
# )


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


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


class AudioRecording(Base):
    """
    Audio recording associated with a riyaz session.
    
    Manages immutable audio evidence while providing structured access 
    to recording segments, following the comprehensive data model design.
    """
    __tablename__ = "audio_recordings"
    
    # Primary identification
    recording_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("riyaz_sessions.session_id", ondelete="CASCADE"), 
        nullable=False, index=True
    )
    
    # File management
    file_path: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    file_format: Mapped[str] = mapped_column(String(10), nullable=False, default="wav")
    sample_rate: Mapped[int] = mapped_column(Integer, nullable=False)
    bit_depth: Mapped[int] = mapped_column(Integer, nullable=False)
    channels: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # Recording context
    take_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    segment_type: Mapped[Optional[str]] = mapped_column(String(20))
    segment_focus: Mapped[Optional[str]] = mapped_column(String(100))  # specific exercise or composition
    saptak_range: Mapped[Optional[str]] = mapped_column(String(20))
    
    # Timing
    start_offset_seconds: Mapped[Optional[float]] = mapped_column(Float)  # Within session
    duration_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Quality indicators
    peak_amplitude: Mapped[Optional[float]] = mapped_column(Float)
    rms_level: Mapped[Optional[float]] = mapped_column(Float)
    clipping_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    noise_floor_db: Mapped[Optional[float]] = mapped_column(Float)
    
    # Legacy fields for backward compatibility
    recording_source: Mapped[str] = mapped_column(String(20), nullable=False)
    raga_context: Mapped[Optional[str]] = mapped_column(String(50), index=True)
    
    # File integrity
    checksum: Mapped[Optional[str]] = mapped_column(String(64))
    
    # Metadata
    recorded_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    processing_status: Mapped[str] = mapped_column(String(20), default="raw")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    
    # Relationships
    session = relationship("RiyazSession", back_populates="audio_recordings")
    pitch_contours = relationship("PitchContour", back_populates="recording", cascade="all, delete-orphan")
    spectral_features = relationship("SpectralFeatures", back_populates="recording", cascade="all, delete-orphan")
    recording_metrics = relationship("RecordingMetrics", back_populates="recording", cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return (
            f"<AudioRecording(recording_id={self.recording_id}, "
            f"session_id={self.session_id}, take={self.take_number}, "
            f"duration={self.duration_seconds}s)>"
        )


class RiyazSession(Base):
    """
    Core model for riyaz practice sessions.
    
    Represents one complete practice session as the fundamental unit of 
    musical development tracking, following the comprehensive data model design.
    """
    __tablename__ = "riyaz_sessions"
    
    # Primary identification
    session_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    
    # Temporal information
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    total_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    active_singing_duration_minutes: Mapped[Optional[int]] = mapped_column(Integer)
    
    # Musical context
    primary_raga: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    secondary_ragas: Mapped[Optional[str]] = mapped_column(JSON)  # JSON array of strings
    reference_sa: Mapped[Optional[float]] = mapped_column(Float)  # Hz
    tempo_range_min: Mapped[Optional[int]] = mapped_column(Integer)  # BPM
    tempo_range_max: Mapped[Optional[int]] = mapped_column(Integer)  # BPM
    
    # Practice structure
    practice_types: Mapped[Optional[str]] = mapped_column(JSON)  # JSON array of practice types
    saptak_focus: Mapped[Optional[str]] = mapped_column(String(20))
    
    # Environmental context
    time_of_day: Mapped[Optional[str]] = mapped_column(String(20))
    physical_state: Mapped[Optional[str]] = mapped_column(String(20))
    mental_focus: Mapped[Optional[int]] = mapped_column(Integer)  # 1-10 scale
    practice_location: Mapped[Optional[str]] = mapped_column(String(50))
    
    # Legacy fields for backward compatibility
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)  # Maps to total_duration_minutes
    raga: Mapped[str] = mapped_column(String(50), nullable=False)  # Maps to primary_raga
    practice_type: Mapped[str] = mapped_column(String(20), nullable=False)
    reference_sa_hz: Mapped[Optional[float]] = mapped_column(Float)  # Maps to reference_sa
    self_assessed_quality: Mapped[int] = mapped_column(Integer, nullable=False)
    fatigue_level: Mapped[int] = mapped_column(Integer, nullable=False)
    mood: Mapped[Optional[str]] = mapped_column(String(20))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    goals_for_session: Mapped[Optional[str]] = mapped_column(Text)
    achievements_noted: Mapped[Optional[str]] = mapped_column(Text)
    challenges_faced: Mapped[Optional[str]] = mapped_column(Text)
    audio_file_path: Mapped[Optional[str]] = mapped_column(String(500))
    audio_quality_score: Mapped[Optional[float]] = mapped_column(Float)
    analysis_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    analysis_version: Mapped[Optional[str]] = mapped_column(String(20))
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    schema_version: Mapped[int] = mapped_column(Integer, default=1)
    
    # Relationships
    audio_recordings = relationship("AudioRecording", back_populates="session", cascade="all, delete-orphan")
    session_metrics = relationship("SessionMetrics", back_populates="session", cascade="all, delete-orphan")
    subjective_assessment = relationship("SubjectiveAssessment", back_populates="session", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self) -> str:
        return (
            f"<RiyazSession(session_id={self.session_id}, "
            f"date={self.date}, raga={self.primary_raga}, "
            f"duration={self.total_duration_minutes}min)>"
        )


class PitchContour(Base):
    """
    Extracted pitch contour data from audio recordings.
    
    Stores recomputable musical characteristics extracted from audio,
    enabling multiple analytical approaches without re-recording.
    """
    __tablename__ = "pitch_contours"
    
    # Primary identification
    contour_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    recording_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("audio_recordings.recording_id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Algorithm information
    extraction_algorithm: Mapped[str] = mapped_column(String(50), nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # Time series data (stored as compressed arrays)
    timestamps: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array, seconds
    frequencies: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array, Hz
    confidences: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array, 0-1
    
    # Derived annotations
    detected_swaras: Mapped[Optional[str]] = mapped_column(JSON)  # time-aligned swara labels
    note_onsets: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array, seconds
    note_offsets: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array, seconds
    
    # Quality metrics
    voiced_percentage: Mapped[Optional[float]] = mapped_column(Float)  # 0-1
    pitch_stability_score: Mapped[Optional[float]] = mapped_column(Float)  # 0-1
    
    # Metadata
    extracted_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    # Relationships
    recording = relationship("AudioRecording", back_populates="pitch_contours")
    
    def __repr__(self) -> str:
        return (
            f"<PitchContour(contour_id={self.contour_id}, "
            f"recording_id={self.recording_id}, "
            f"algorithm={self.extraction_algorithm})>"
        )


class SpectralFeatures(Base):
    """
    Extracted spectral features from audio recordings.
    
    Stores spectral characteristics and amplitude features for 
    comprehensive audio analysis.
    """
    __tablename__ = "spectral_features"
    
    # Primary identification
    features_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    recording_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("audio_recordings.recording_id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Spectral characteristics (stored as compressed arrays)
    spectral_centroid: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array over time
    spectral_rolloff: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array over time
    zero_crossing_rate: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array over time
    mfcc_coefficients: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # 2D Float array, time x coefficients
    
    # Amplitude features
    rms_energy: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array over time
    amplitude_envelope: Mapped[Optional[bytes]] = mapped_column(LargeBinary)  # Float array over time
    
    # Breath and silence detection
    silence_segments: Mapped[Optional[str]] = mapped_column(JSON)  # Array of start/end timestamps
    breath_markers: Mapped[Optional[str]] = mapped_column(JSON)  # Array of timestamps
    
    # Metadata
    extracted_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    # Relationships
    recording = relationship("AudioRecording", back_populates="spectral_features")
    
    def __repr__(self) -> str:
        return (
            f"<SpectralFeatures(features_id={self.features_id}, "
            f"recording_id={self.recording_id})>"
        )


class SessionMetrics(Base):
    """
    Computed analytical metrics at session level.
    
    Stores session-level performance metrics and scores to support
    both immediate feedback and long-term trend analysis.
    """
    __tablename__ = "session_metrics"
    
    # Primary identification
    metrics_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("riyaz_sessions.session_id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Algorithm information
    computation_algorithm: Mapped[str] = mapped_column(String(50), nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # Pitch accuracy (per raga/swara)
    swara_accuracy_stats: Mapped[Optional[str]] = mapped_column(JSON)  # Nested object with swara statistics
    
    # Stability metrics
    sustained_note_stability: Mapped[Optional[float]] = mapped_column(Float)  # 0-1, pitch consistency during holds
    transition_smoothness: Mapped[Optional[float]] = mapped_column(Float)  # 0-1, glide quality between swaras
    vibrato_consistency: Mapped[Optional[float]] = mapped_column(Float)  # 0-1, ornament regularity
    
    # Temporal metrics
    rhythm_consistency: Mapped[Optional[float]] = mapped_column(Float)  # 0-1, tempo maintenance
    phrase_timing_accuracy: Mapped[Optional[float]] = mapped_column(Float)  # 0-1, musical phrasing
    
    # Fatigue indicators
    pitch_drift_over_time: Mapped[Optional[float]] = mapped_column(Float)  # cents/minute
    amplitude_decay_rate: Mapped[Optional[float]] = mapped_column(Float)  # dB/minute
    accuracy_degradation: Mapped[Optional[float]] = mapped_column(Float)  # change from start to end
    
    # Aggregate scores
    technical_proficiency_score: Mapped[Optional[float]] = mapped_column(Float)  # 0-100
    musical_expression_score: Mapped[Optional[float]] = mapped_column(Float)  # 0-100
    overall_session_score: Mapped[Optional[float]] = mapped_column(Float)  # 0-100
    
    # Metadata
    computed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    # Relationships
    session = relationship("RiyazSession", back_populates="session_metrics")
    
    def __repr__(self) -> str:
        return (
            f"<SessionMetrics(metrics_id={self.metrics_id}, "
            f"session_id={self.session_id}, "
            f"overall_score={self.overall_session_score})>"
        )


class RecordingMetrics(Base):
    """
    Computed analytical metrics at recording level.
    
    Stores fine-grained analysis for individual recordings within sessions.
    """
    __tablename__ = "recording_metrics"
    
    # Primary identification
    metrics_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    recording_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("audio_recordings.recording_id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Fine-grained analysis
    note_level_accuracy: Mapped[Optional[str]] = mapped_column(JSON)  # Array of per-note deviation measurements
    ornament_detection: Mapped[Optional[str]] = mapped_column(JSON)  # Array of meend, gamak, andolan instances
    breath_management_score: Mapped[Optional[float]] = mapped_column(Float)  # 0-1
    
    # Comparative metrics
    improvement_from_previous: Mapped[Optional[float]] = mapped_column(Float)  # delta from last similar recording
    consistency_with_session: Mapped[Optional[float]] = mapped_column(Float)  # alignment with session averages
    
    # Metadata
    computed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    # Relationships
    recording = relationship("AudioRecording", back_populates="recording_metrics")
    
    def __repr__(self) -> str:
        return (
            f"<RecordingMetrics(metrics_id={self.metrics_id}, "
            f"recording_id={self.recording_id})>"
        )


class SubjectiveAssessment(Base):
    """
    Subjective self-assessment and reflection data.
    
    Captures human insight and subjective experience to complement 
    objective metrics and provide holistic practice understanding.
    """
    __tablename__ = "subjective_assessments"
    
    # Primary identification
    assessment_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("riyaz_sessions.session_id", ondelete="CASCADE"),
        nullable=False, index=True
    )
    
    # Physical state
    vocal_condition: Mapped[Optional[str]] = mapped_column(String(20))
    breath_control_feeling: Mapped[Optional[int]] = mapped_column(Integer)  # 1-10 scale
    throat_comfort: Mapped[Optional[int]] = mapped_column(Integer)  # 1-10 scale
    physical_tension: Mapped[Optional[int]] = mapped_column(Integer)  # 1-10 scale, reverse scored
    
    # Mental state
    concentration_level: Mapped[Optional[int]] = mapped_column(Integer)  # 1-10 scale
    musical_satisfaction: Mapped[Optional[int]] = mapped_column(Integer)  # 1-10 scale
    emotional_connection: Mapped[Optional[int]] = mapped_column(Integer)  # 1-10 scale
    practice_motivation: Mapped[Optional[int]] = mapped_column(Integer)  # 1-10 scale
    
    # Specific observations
    noted_improvements: Mapped[Optional[str]] = mapped_column(Text)  # free-form reflection
    identified_challenges: Mapped[Optional[str]] = mapped_column(Text)  # specific difficulties encountered
    breakthrough_moments: Mapped[Optional[str]] = mapped_column(Text)  # insights or achievements
    technical_focus_areas: Mapped[Optional[str]] = mapped_column(JSON)  # Array of specific skills worked on
    
    # Goals and intentions
    session_goals_met: Mapped[Optional[bool]] = mapped_column(Boolean)
    next_session_intentions: Mapped[Optional[str]] = mapped_column(Text)
    
    # Metadata
    assessment_time: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    assessment_delay_minutes: Mapped[Optional[int]] = mapped_column(Integer)  # time between session end and reflection
    
    # Relationships
    session = relationship("RiyazSession", back_populates="subjective_assessment")
    
    def __repr__(self) -> str:
        return (
            f"<SubjectiveAssessment(assessment_id={self.assessment_id}, "
            f"session_id={self.session_id}, "
            f"vocal_condition={self.vocal_condition})>"
        )


class DailySummary(Base):
    """
    Pre-computed daily practice summaries.
    
    Aggregated analytical summaries that enable efficient querying 
    and visualization while remaining reproducible from source data.
    """
    __tablename__ = "daily_summaries"
    
    # Primary identification
    summary_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, unique=True, index=True)
    practitioner_id: Mapped[Optional[str]] = mapped_column(String(36))  # for multi-user support
    
    # Aggregate session data
    total_practice_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    session_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    primary_ragas_practiced: Mapped[Optional[str]] = mapped_column(JSON)  # Array of raga names
    
    # Performance averages
    avg_technical_score: Mapped[Optional[float]] = mapped_column(Float)
    avg_musical_expression: Mapped[Optional[float]] = mapped_column(Float)
    avg_pitch_accuracy: Mapped[Optional[float]] = mapped_column(Float)
    avg_stability_score: Mapped[Optional[float]] = mapped_column(Float)
    
    # Consistency indicators
    session_consistency: Mapped[Optional[float]] = mapped_column(Float)  # variance between sessions
    raga_focus_consistency: Mapped[Optional[float]] = mapped_column(Float)  # depth vs breadth
    
    # Subjective averages
    avg_satisfaction: Mapped[Optional[float]] = mapped_column(Float)
    avg_vocal_condition: Mapped[Optional[float]] = mapped_column(Float)
    avg_concentration: Mapped[Optional[float]] = mapped_column(Float)
    
    # Metadata
    computed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    source_data_version: Mapped[Optional[str]] = mapped_column(String(20))
    
    def __repr__(self) -> str:
        return (
            f"<DailySummary(summary_id={self.summary_id}, "
            f"date={self.date}, sessions={self.session_count}, "
            f"minutes={self.total_practice_minutes})>"
        )


class RollingAverages(Base):
    """
    Rolling average metrics for trend analysis.
    
    Pre-computed rolling windows that enable pattern recognition 
    across multiple time scales.
    """
    __tablename__ = "rolling_averages"
    
    # Primary identification
    average_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    end_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    window_days: Mapped[int] = mapped_column(Integer, nullable=False, index=True)  # 7, 30, 90, 365
    
    # Trend metrics
    technical_trend: Mapped[Optional[float]] = mapped_column(Float)  # slope of improvement
    consistency_trend: Mapped[Optional[float]] = mapped_column(Float)
    practice_frequency_trend: Mapped[Optional[float]] = mapped_column(Float)
    
    # Comparative metrics
    percentile_rank_technical: Mapped[Optional[float]] = mapped_column(Float)  # vs historical self
    percentile_rank_consistency: Mapped[Optional[float]] = mapped_column(Float)
    
    # Metadata
    computed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    def __repr__(self) -> str:
        return (
            f"<RollingAverages(average_id={self.average_id}, "
            f"end_date={self.end_date}, window={self.window_days}d)>"
        )


class ConsistencyIndices(Base):
    """
    Consistency measurement indices.
    
    Tracks various forms of consistency in practice patterns
    and performance over time.
    """
    __tablename__ = "consistency_indices"
    
    # Primary identification
    index_id: Mapped[uuid.UUID] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    
    # Temporal consistency
    practice_frequency_score: Mapped[Optional[float]] = mapped_column(Float)  # regularity of sessions
    session_length_consistency: Mapped[Optional[float]] = mapped_column(Float)  # duration stability
    time_of_day_consistency: Mapped[Optional[float]] = mapped_column(Float)  # schedule regularity
    
    # Musical consistency
    raga_focus_consistency: Mapped[Optional[float]] = mapped_column(Float)  # depth vs exploration
    technical_consistency: Mapped[Optional[float]] = mapped_column(Float)  # performance stability
    improvement_rate_consistency: Mapped[Optional[float]] = mapped_column(Float)  # steady vs erratic progress
    
    # Metadata
    computed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    def __repr__(self) -> str:
        return (
            f"<ConsistencyIndices(index_id={self.index_id}, "
            f"period={self.start_date} to {self.end_date})>"
        )