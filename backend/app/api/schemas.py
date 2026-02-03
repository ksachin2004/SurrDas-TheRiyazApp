"""
Pydantic schemas for API request/response validation.

Defines data transfer objects for all API endpoints with proper validation.
Separates input schemas (for requests) from output schemas (for responses).
"""

import uuid
from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


# Session Schemas
class SessionCreate(BaseModel):
    """Schema for creating a new riyaz session."""
    
    date: date = Field(..., description="Practice session date")
    start_time: datetime = Field(..., description="Session start time")
    duration_minutes: int = Field(
        ..., ge=1, le=480, description="Session duration in minutes (1-480)"
    )
    raga: str = Field(..., min_length=1, max_length=50, description="Raga practiced")
    practice_type: str = Field(..., description="Type of practice")
    reference_sa_hz: Optional[float] = Field(
        None, ge=100.0, le=500.0, description="Sa reference frequency in Hz"
    )
    self_assessed_quality: int = Field(
        ..., ge=1, le=5, description="Self-assessed quality (1-5 scale)"
    )
    fatigue_level: int = Field(
        ..., ge=1, le=5, description="Fatigue level (1-5 scale)"
    )
    mood: Optional[str] = Field(None, description="Practice mood")
    practice_location: Optional[str] = Field(
        None, max_length=50, description="Practice location"
    )
    notes: Optional[str] = Field(None, description="Session notes")
    goals_for_session: Optional[str] = Field(None, description="Session goals")
    achievements_noted: Optional[str] = Field(None, description="Noted achievements")
    challenges_faced: Optional[str] = Field(None, description="Challenges encountered")
    
    @field_validator("date")
    @classmethod
    def validate_date_not_future(cls, v: date) -> date:
        """Ensure session date is not in the future."""
        if v > date.today():
            raise ValueError("Session date cannot be in the future")
        return v
    
    model_config = {
        "json_encoders": {
            date: lambda v: v.isoformat(),
            datetime: lambda v: v.isoformat(),
        }
    }


class SessionUpdate(BaseModel):
    """Schema for updating a riyaz session."""
    
    date: Optional[date] = None
    start_time: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=1, le=480)
    raga: Optional[str] = Field(None, min_length=1, max_length=50)
    practice_type: Optional[str] = None
    reference_sa_hz: Optional[float] = Field(None, ge=100.0, le=500.0)
    self_assessed_quality: Optional[int] = Field(None, ge=1, le=5)
    fatigue_level: Optional[int] = Field(None, ge=1, le=5)
    mood: Optional[str] = None
    practice_location: Optional[str] = Field(None, max_length=50)
    notes: Optional[str] = None
    goals_for_session: Optional[str] = None
    achievements_noted: Optional[str] = None
    challenges_faced: Optional[str] = None
    
    @field_validator("date")
    @classmethod
    def validate_date_not_future(cls, v: Optional[date]) -> Optional[date]:
        """Ensure session date is not in the future."""
        if v and v > date.today():
            raise ValueError("Session date cannot be in the future")
        return v
    
    model_config = {
        "json_encoders": {
            date: lambda v: v.isoformat() if v else None,
            datetime: lambda v: v.isoformat() if v else None,
        }
    }


class SessionResponse(BaseModel):
    """Schema for riyaz session response."""
    
    session_id: uuid.UUID
    date: date
    start_time: datetime
    duration_minutes: int
    raga: str
    practice_type: str
    reference_sa_hz: Optional[float]
    self_assessed_quality: int
    fatigue_level: int
    mood: Optional[str]
    practice_location: Optional[str]
    notes: Optional[str]
    goals_for_session: Optional[str]
    achievements_noted: Optional[str]
    challenges_faced: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    model_config = {"from_attributes": True}


class SessionListResponse(BaseModel):
    """Schema for paginated session list response."""
    
    sessions: List[SessionResponse]
    total_count: int
    page: int
    page_size: int
    has_next: bool
    has_previous: bool


class SessionSummaryStats(BaseModel):
    """Schema for session summary statistics."""
    
    total_sessions: int
    total_minutes: int
    average_duration: float
    practice_days: int
    unique_ragas: int
    current_streak_days: int
    consistency_percentage: float
    average_sessions_per_day: float
    raga_distribution: List[dict]
    
    model_config = {
        "json_encoders": {
            datetime: lambda v: v.isoformat() if v else None,
        }
    }


# Audio Schemas
class AudioUploadResponse(BaseModel):
    """Schema for audio upload response."""
    
    recording_id: uuid.UUID
    session_id: uuid.UUID
    take_number: int
    duration_seconds: float
    file_size_bytes: int
    message: str
    
    model_config = {
        "json_encoders": {
            uuid.UUID: lambda v: str(v),
        }
    }


class AudioRecordingResponse(BaseModel):
    """Schema for audio recording response."""
    
    recording_id: uuid.UUID
    session_id: uuid.UUID
    take_number: int
    file_path: str
    original_filename: str
    duration_seconds: float
    sample_rate: int
    channels: int
    bit_depth: int
    file_size_bytes: int
    checksum: str
    format: str
    uploaded_at: datetime
    
    model_config = {"from_attributes": True}


class AudioListResponse(BaseModel):
    """Schema for audio recordings list response."""
    
    recordings: List[AudioRecordingResponse]
    total_count: int
    session_id: uuid.UUID
    
    model_config = {
        "json_encoders": {
            uuid.UUID: lambda v: str(v),
        }
    }


class AudioMetadataResponse(BaseModel):
    """Schema for detailed audio metadata response."""
    
    recording_id: uuid.UUID
    session_id: uuid.UUID
    file_path: str
    duration_seconds: float
    sample_rate: int
    channels: int
    bit_depth: int
    file_size_bytes: int
    checksum: str
    format: str
    integrity_verified: bool
    uploaded_at: datetime
    
    model_config = {
        "from_attributes": True,
        "json_encoders": {
            datetime: lambda v: v.isoformat(),
            uuid.UUID: lambda v: str(v),
        }
    }


# Health Check Schemas
class HealthCheckResponse(BaseModel):
    """Schema for health check response."""
    
    status: str = Field(..., description="Service status")
    timestamp: datetime = Field(..., description="Check timestamp")
    version: str = Field(..., description="Application version")
    database_connected: bool = Field(..., description="Database connectivity status")
    data_directories_exist: bool = Field(..., description="Data directories status")
    
    model_config = {
        "json_encoders": {
            datetime: lambda v: v.isoformat(),
        }
    }


# Error Schemas
class ErrorResponse(BaseModel):
    """Schema for error responses."""
    
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: Optional[dict] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    
    model_config = {
        "json_encoders": {
            datetime: lambda v: v.isoformat(),
        }
    }