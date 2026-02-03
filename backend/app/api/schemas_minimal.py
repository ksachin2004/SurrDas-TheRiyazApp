"""
Minimal Pydantic schemas to test recursion issue.
"""

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field


class SessionCreateMinimal(BaseModel):
    """Minimal schema for creating a new riyaz session."""
    
    date: date
    start_time: datetime
    duration_minutes: int
    raga: str
    practice_type: str
    self_assessed_quality: int
    fatigue_level: int
    mood: Optional[str] = None
    notes: Optional[str] = None


class SessionResponseMinimal(BaseModel):
    """Minimal schema for session response."""
    
    session_id: str
    date: date
    start_time: datetime
    duration_minutes: int
    raga: str
    practice_type: str
    self_assessed_quality: int
    fatigue_level: int
    mood: Optional[str] = None
    notes: Optional[str] = None
    
    model_config = {"from_attributes": True}