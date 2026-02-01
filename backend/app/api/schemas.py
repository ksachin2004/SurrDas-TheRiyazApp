"""
Pydantic schemas for API request/response validation.

Defines data transfer objects for all API endpoints with proper validation.
Separates input schemas (for requests) from output schemas (for responses).
"""

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, validator

from ..database.models import Mood, PracticeType, RecordingSource


class SessionCreateRequest(BaseModel):
    """Schema for creating a new riyaz session."""
    
    date: datetime = Field(..., description="Practice session date")
    start_time: datetime = Field(..., description="Session start time")
    duration_minutes: int = Field(
        ..., ge=1, le=300, description="Session duration in minutes (1-300)"
    )
    raga: str = Field(..., min_length=1, max_length=50, description="Raga practiced")
    practice_type: PracticeType = Field(..., description="Type of practice")
    reference_sa_hz: Optional[float] = Field(
        None, ge=80.0, le=400.0, description="Sa reference frequency in Hz"
    )
    self_assessed_quality: int = Field(
        ..., ge=1, le=5, description="Self-assessed quality (1-5 scale)"
    )
    fatigue_level: int = Field(
        ..., ge=1, le=5, description="Fatigue level (1-5 scale)"
    )
    mood: Optional[Mood] = Field(None, description="Practice mood")
    practice_location: Optional[str] = Field(
        None, max_length=50, description="Practice location"
    )
    notes: Optional[str] = Field(None, description="Session notes")
    goals_for_session: Optional[str] = Field(None, description="Session goals")
    achievements_noted: Optional[str] = Field(None, description="Noted achievements")
    challenges_faced: Optional[str] = Field(None, description="Challenges encountered")
    
    @validator("date", "start_time")
    def validate_datetime_not_future(cls, v: datetime) -> datetime:
        """Ensure session times are not in the future."""
        if v > datetime.now():
            raise ValueError("Session date/time cannot be in the future")
        return v
    
    @validator("duration_minutes")
    def validate_reasonable_duration(cls, v: int) -> int:
        """Validate session duration is reasonable."""
        if v < 5:
            raise ValueError("Session duration must be at least 5 minutes")
        if v > 240:  # 4 hours
            raise ValueError("Session duration cannot exceed 4 hours")
        return v
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }


class SessionResponse(BaseModel):
    """Schema for riyaz session response."""
    
    session_id: uuid.UUID
    date: datetime
    start_time: datetime
    duration_minutes: int
    raga: str
    practice_type: PracticeType
    reference_sa_hz: Optional[float]
    self_assessed_quality: int
    fatigue_level: int
    mood: Optional[Mood]
    practice_location: Optional[str]
    notes: Optional[str]
    goals_for_session: Optional[str]
    achievements_noted: Optional[str]
    challenges_faced: Optional[str]
    audio_file_path: Optional[str]
    audio_quality_score: Optional[float]
    analysis_completed: bool
    analysis_version: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            uuid.UUID: lambda v: str(v),
        }


class SessionListResponse(BaseModel):
    """Schema for paginated session list response."""
    
    sessions: list[SessionResponse]
    total_count: int
    page: int
    page_size: int
    has_next: bool
    has_previous: bool


class SessionSummaryResponse(BaseModel):
    """Schema for session summary statistics."""
    
    total_sessions: int
    total_practice_minutes: int
    average_session_duration: float
    most_practiced_raga: str
    average_quality_score: float
    practice_streak_days: int
    last_session_date: Optional[datetime]
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }


class HealthCheckResponse(BaseModel):
    """Schema for health check response."""
    
    status: str = Field(..., description="Service status")
    timestamp: datetime = Field(..., description="Check timestamp")
    version: str = Field(..., description="Application version")
    database_connected: bool = Field(..., description="Database connectivity status")
    data_directories_exist: bool = Field(..., description="Data directories status")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }


class AudioRecordingResponse(BaseModel):
    """Schema for audio recording response."""
    
    recording_id: uuid.UUID
    session_id: str
    file_path: str
    duration_seconds: float
    sample_rate: int
    channels: int
    bit_depth: int
    recording_source: RecordingSource
    raga_context: Optional[str]
    take_number: int
    file_size_bytes: int
    checksum: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            uuid.UUID: lambda v: str(v),
        }


class AudioUploadResponse(BaseModel):
    """Schema for audio upload response."""
    
    recording_id: uuid.UUID
    session_id: str
    take_number: int
    duration_seconds: float
    file_size_bytes: int
    message: str
    
    class Config:
        json_encoders = {
            uuid.UUID: lambda v: str(v),
        }


class AudioListResponse(BaseModel):
    """Schema for audio recordings list response."""
    
    recordings: list[AudioRecordingResponse]
    total_count: int
    session_id: str


class AudioMetadataResponse(BaseModel):
    """Schema for detailed audio metadata response."""
    
    recording_id: uuid.UUID
    session_id: str
    file_path: str
    duration_seconds: float
    sample_rate: int
    channels: int
    bit_depth: int
    recording_source: RecordingSource
    raga_context: Optional[str]
    take_number: int
    file_size_bytes: int
    checksum: Optional[str]
    created_at: datetime
    
    # Additional metadata
    format_info: str
    audio_summary: str
    file_exists: bool
    integrity_verified: Optional[bool]
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
            uuid.UUID: lambda v: str(v),
        }


class ErrorResponse(BaseModel):
    """Schema for error responses."""
    
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[dict] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.now, description="Error timestamp")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }